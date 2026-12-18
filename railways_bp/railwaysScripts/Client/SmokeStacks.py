# -*- coding: utf-8 -*-

import random
import time

from ..CreateSDK.ClientInteractions import isShifting, registerBlockUseInterceptor
from ..CreateSDK.Ecs import System, registerSystem
from ..QuModLibs.Client import clientApi
from ..Shared import ClientSettings, SmokeStacks, SmokeStyles
from ..Shared.SmokeStackEcs import COMPONENT, registerBlocks
from ..Shared.SmokeTrails import MovingSmoke, TrailOptions, animationSpeed
from . import Settings

MOVING_EFFECT = "railways:smoke_puff_moving"
PUSH_EFFECT = "railways:chimney_push"
PUSH_SECONDS = 1.5
MAX_CATCH_UP = 4
MOUNTED_FAN = "railways:smokestack_diesel_fan_mounted"
_ext = [None]
_tileEulers = {}
REFRESH_FRAMES = 10
RETIRE_SECONDS = 17.0
SYSTEM_PRIORITY = 540


def registerSmokeStacksClient(ctx):
    _ext[0] = ctx.ext
    registerBlocks(ctx.ext)
    registerBlockUseInterceptor(_claims)
    _registerSystem()
    if ctx.hasCapability("contraption_actor_visuals"):
        ctx.ext.contraptions.registerActorVisual(sorted(SmokeStacks.SMOKING), _noEntities, trailFrame, trailData,
                                                 trailRemoved)
        ctx.ext.contraptions.registerActorVisual(SmokeStacks.DIESEL, fanProvider, fanFrame)


def _claims(args):
    if args.get("blockName") not in SmokeStacks.ALL:
        return False
    if not isShifting():
        return True
    held = clientApi.GetEngineCompFactory().CreateItem(clientApi.GetLocalPlayerId()).GetCarriedItem()
    return not (held and held.get("count", 0) > 0)


def smokeLook():
    style = Settings.get(ClientSettings.SMOKE_TYPE)
    if style != SmokeStyles.OLD:
        return style, None, False
    return style, Settings.get(ClientSettings.OLD_QUALITY), Settings.isEnabled(ClientSettings.OLD_THICKER)


def wantedSmoke(entity, comp):
    if comp is None or not entity.active or not comp.enabled or entity.blockPos is None:
        return None
    emission = SmokeStacks.emissionOf(entity.blockName)
    if emission is None:
        return None
    pos = entity.blockPos
    if not Settings.isEnabled(ClientSettings.SMOKE) or not Settings.inRange(pos, entity.dimensionId):
        return None
    offsetY, dx, dy, dz = emission
    y = pos[1] + SmokeStacks.heightOffset(comp.height) + offsetY + 0.5
    return (pos[0] + 0.5, y, pos[2] + 0.5), SmokeStacks.smokeColumn(comp.color, comp.soul), (dx, dy, dz), smokeLook()


def _particles():
    return clientApi.GetEngineCompFactory().CreateParticleSystem(None)


def _start(wanted):
    particles = _particles()
    ids = []
    for effect, pos, variables in SmokeStyles.stillEmitters(wanted[3], wanted[0], wanted[1], wanted[2]):
        parId = particles.Create(effect, pos, (0, 0, 0))
        if not parId:
            continue
        for name, value in sorted(variables.items()):
            particles.SetVariable(parId, name, float(value))
        ids.append(parId)
    return tuple(ids) or None


def _registerSystem():
    @registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)
    class RailwaysSmokeStackSmokeSystem(System):
        requiredComponents = [COMPONENT]

        def __init__(self, world):
            super(RailwaysSmokeStackSmokeSystem, self).__init__(world)
            self._emitters = {}
            self._retiring = []
            self._fans = {}
            self._frame = 0

        def onEntityRemoved(self, entity):
            self._drop(entity.id, now=True)
            super(RailwaysSmokeStackSmokeSystem, self).onEntityRemoved(entity)

        def onEntitySilentRemoved(self, entity):
            self._drop(entity.id, now=True)
            super(RailwaysSmokeStackSmokeSystem, self).onEntitySilentRemoved(entity)

        def onDimensionChanged(self, toDimensionId):
            for entityId in list(self._emitters):
                self._drop(entityId, now=True)
            for parId, _ in self._retiring:
                _particles().Remove(parId)
            self._retiring = []

        def _drop(self, entityId, now=False):
            current = self._emitters.pop(entityId, None)
            if current is None:
                return
            particles = _particles()
            for parId in current[0]:
                if now:
                    particles.Remove(parId)
                    continue
                particles.SetVariable(parId, "variable.on", 0.0)
                self._retiring.append((parId, time.time() + RETIRE_SECONDS))

        def update(self, dt=0):
            self._frame += 1
            if self._frame % REFRESH_FRAMES:
                return
            particles = _particles()
            matched = set()
            for entity in list(self._matchedEntities):
                matched.add(entity.id)
                if entity.blockName == SmokeStacks.DIESEL:
                    syncFan(entity, entity.getComponent(COMPONENT), self._fans)
                    continue
                wanted = wantedSmoke(entity, entity.getComponent(COMPONENT))
                current = self._emitters.get(entity.id)
                if current is not None and current[1] == wanted and not particles.Exist(current[0][0]):
                    self._emitters.pop(entity.id)
                    current = None
                if current is not None and current[1] != wanted:
                    self._drop(entity.id)
                    current = None
                if current is None and wanted is not None:
                    parId = _start(wanted)
                    if parId:
                        self._emitters[entity.id] = (parId, wanted)
            for entityId in [key for key in self._emitters if key not in matched]:
                self._drop(entityId, now=True)
            for entityId in [key for key in self._fans if key not in matched]:
                self._fans.pop(entityId)
            now = time.time()
            if self._retiring and self._retiring[0][1] <= now:
                keep = []
                for parId, deadline in self._retiring:
                    if deadline <= now:
                        particles.Remove(parId)
                    else:
                        keep.append((parId, deadline))
                self._retiring = keep


def _noEntities(view):
    return None


def trailData(view, payload):
    view.temporaryData["kind"] = payload.get("kind")
    view.temporaryData["disabled"] = bool(payload.get("disabled"))


def trailRemoved(view):
    particles = _particles()
    state = view.temporaryData
    for parId in state.pop("puffs", {}).values():
        particles.Remove(parId)
    for parId, _ in state.pop("pushes", []):
        particles.Remove(parId)


def rotated(quat, vector):
    x, y, z, w = quat
    vx, vy, vz = vector
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx)


def _smokeAllowed(pos):
    return Settings.isEnabled(ClientSettings.SMOKE) and Settings.inRange(pos)


def trailOptions():
    return TrailOptions(ClientSettings.smokeAmount(Settings.get(ClientSettings.SMOKE_AMOUNT)),
                        Settings.isEnabled(ClientSettings.FASTER_PUFFS), Settings.isEnabled(ClientSettings.STEAM),
                        Settings.get(ClientSettings.SMOKE_TYPE))


def trailFrame(view, frame):
    emission = SmokeStacks.emissionOf(view.blockName)
    if emission is None:
        return
    state = view.temporaryData
    data = view.data or {}
    lift = rotated(frame.quat, (0.0, SmokeStacks.heightOffset(int(data.get("height", 0))), 0.0))
    center = frame.center
    mouth = (center[0] + lift[0], center[1] + lift[1] + emission[0], center[2] + lift[2])
    particles = _particles()
    now = time.time()
    alive = []
    for parId, until in state.get("pushes", []):
        if until > now:
            particles.SetPos(parId, mouth)
            alive.append((parId, until))
        else:
            particles.Remove(parId)
    state["pushes"] = alive
    tick = int(now * 20)
    last = state.get("tick")
    state["tick"] = tick
    if last is None:
        state["trail"] = MovingSmoke(tick)
        return
    steps = min(tick - last, MAX_CATCH_UP)
    if steps <= 0 or state.get("disabled") or not bool((view.states or {}).get(SmokeStacks.STATE_ENABLED, True)):
        return
    if not _smokeAllowed(center):
        return
    color, soul = int(data.get("color", -1)), bool(data.get("soul"))
    extraSmoke = view.blockName != SmokeStacks.CABOOSE
    options = trailOptions()
    out = []
    for offset in range(steps):
        out.extend(state["trail"].tick(tick - steps + 1 + offset, float(frame.speed or 0.0), state.get("kind"), color, soul,
                                       extraSmoke, random, options))
    look = (smokeLook(), SmokeStacks.smokeColumn(color, soul), ClientSettings.oldLifetime(Settings.get(ClientSettings.OLD_LIFETIME)))
    _emit(state, out, mouth, emission[1:], now, look)


def _puffEmitter(state, key, spread, pos):
    particles = _particles()
    puffs = state.setdefault("puffs", {})
    parId = puffs.get(key)
    if parId is not None and particles.Exist(parId):
        particles.SetPos(parId, pos)
        return parId
    parId = particles.Create(MOVING_EFFECT, pos, (0, 0, 0))
    if not parId:
        return None
    column, small, fast = key
    for name, value in (("variable.color", column), ("variable.small", 1 if small else 0), ("variable.fast", 1 if fast else 0),
                        ("variable.dx", spread[0]), ("variable.dy", spread[1]), ("variable.dz", spread[2])):
        particles.SetVariable(parId, name, float(value))
    puffs[key] = parId
    return parId


def _styleEmitter(state, effect, pos):
    particles = _particles()
    emitters = state.setdefault("puffs", {})
    parId = emitters.get(effect)
    if parId is not None and particles.Exist(parId):
        particles.SetPos(parId, pos)
        return parId
    parId = particles.Create(effect, pos, (0, 0, 0))
    if parId:
        emitters[effect] = parId
    return parId


def _emitStyled(state, item, mouth, spread, look):
    particles = _particles()
    smokeLookNow, column, lifetime = look
    _, count, speedMultiplier = item
    for effect, pos, variables, emits in SmokeStyles.trailEmitters(smokeLookNow, mouth, column, spread, speedMultiplier, count,
                                                                     lifetime):
        parId = _styleEmitter(state, effect, pos)
        if not parId:
            continue
        for name, value in sorted(variables.items()):
            particles.SetVariable(parId, name, float(value))
        for _ in range(emits):
            particles.EmitManually(parId)


def _emit(state, out, mouth, spread, now, look=None):
    particles = _particles()
    puffPos = (mouth[0], mouth[1] + 0.5, mouth[2])
    for item in out:
        if item[0] == "smoke":
            _emitStyled(state, item, mouth, spread, look)
            continue
        if item[0] == "push":
            parId = particles.Create(PUSH_EFFECT, mouth, (0, 0, 0))
            if parId:
                particles.SetVariable(parId, "variable.color", float(item[1]))
                particles.SetVariable(parId, "variable.small", 1.0 if item[2] else 0.0)
                state.setdefault("pushes", []).append((parId, now + PUSH_SECONDS))
            continue
        _, column, small, fast, count = item
        parId = _puffEmitter(state, (column, small, fast), spread, puffPos)
        for _ in range(count if parId else 0):
            particles.EmitManually(parId)


def tileEuler(face):
    if face not in _tileEulers:
        x, y, z, w = SmokeStacks.fanQuat(face)
        euler = _ext[0].contraptions.boneEuler((-x, y, -z, w)) if _ext[0] is not None else None
        if euler is None:
            return None
        _tileEulers[face] = tuple(float(v) for v in euler)
    return _tileEulers[face]


def syncFan(entity, comp, written):
    if comp is None or entity.blockPos is None:
        return
    pos = tuple(entity.blockPos)
    info = clientApi.GetEngineCompFactory().CreateBlockInfo(clientApi.GetLevelId())
    current = info.GetBlockEntityMolangValue(pos, "variable.fan_target")
    euler = tileEuler(int(comp.facing))
    if current is None or euler is None:
        return
    target = SmokeStacks.FAN_RPM if comp.enabled else 0.0
    names = ("variable.face_rx", "variable.face_ry", "variable.face_rz")
    faceNow = [info.GetBlockEntityMolangValue(pos, name) for name in names]
    if abs(float(current) - target) < 1e-3 and all(value is not None and abs(float(value) - want) < 1e-3
                                                     for value, want in zip(faceNow, euler)):
        written[entity.id] = (target, int(comp.facing))
        return
    wanted = (target, int(comp.facing))
    for name, value in zip(names, euler):
        info.SetBlockEntityMolangValue(pos, name, value)
    info.SetBlockEntityMolangValue(pos, "variable.fan_target", target)
    if written.get(entity.id) in (None, wanted):
        info.SetBlockEntityMolangValue(pos, "variable.fan_rpm", target)
    written[entity.id] = wanted


def fanProvider(view):
    face = SmokeStacks.faceIndex((view.states or {}).get("minecraft:block_face", "up"))
    euler = _ext[0].contraptions.boneEuler(SmokeStacks.fanQuat(face)) if _ext[0] is not None else None
    if euler is None:
        return None
    return [{"entityType": MOUNTED_FAN, "core": tuple(float(v) for v in euler), "molang": {"query.mod.fan_angle": 0.0}}]


def fanFrame(view, frame):
    state = view.temporaryData
    enabled = bool((view.states or {}).get(SmokeStacks.STATE_ENABLED, True))
    if "limiter" not in state:
        state.update({"limiter": 1.0 if enabled else 0.0, "angle": 0.0,
                      "rpm": SmokeStacks.contraptionFanRpm((100 / 800.0) ** 2)})
    dt = float(frame.dt or 0.0)
    if enabled:
        state["rpm"] = SmokeStacks.contraptionFanRpm(((animationSpeed(float(frame.speed or 0.0)) + 100) / 800.0) ** 2)
    state["limiter"] += ((1.0 if enabled else 0.0) - state["limiter"]) * min(1.0, dt * 20 * 0.05)
    state["angle"] = (state["angle"] + dt * state["rpm"] * state["limiter"] * 6.0) % 360.0
    factory = clientApi.GetEngineCompFactory()
    for entityId in frame.entityIds or ():
        factory.CreateQueryVariable(entityId).Set("query.mod.fan_angle", state["angle"])
