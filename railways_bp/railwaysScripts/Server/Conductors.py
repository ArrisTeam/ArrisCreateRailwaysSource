# -*- coding: utf-8 -*-

import math

from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.RemoteControl import MANAGER, seatRidersOf
from ..CreateSDK.ServerInteractions import _registerHandler
from ..QuModLibs.Server import levelId, serverApi
from ..QuModLibs.Systems.Loader.Server import LoaderSystem
from ..Shared import Conductors, Whistles
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()
COLOR_KEY = "railways:color"
_NO_RIDE = "-1"
TARGET_KEY = "railways:target"
EVENT_WATCH_PLAYERS = "railways:watch_players"
EVENT_WATCH_BLOCK = "railways:watch_block"
AI_INTERVAL = 2
SEARCH_INTERVAL = 20
SYSTEM_PRIORITY = 545
_CREATIVE = 1
_FACINGS = ((0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))
_conductors = {}
_tick = [0]


def registerConductors(ctx):
    _registerHandler(0, _isCapOnCasing, _spawnFromCap, True)
    listenServerEvent("AddEntityServerEvent", _onAdded)
    listenServerEvent("EntityRemoveEvent", _onRemoved)
    listenServerEvent("PlayerDoInteractServerEvent", _onInteract)
    listenServerEvent("DamageEvent", _onDamage)
    listenServerEvent("MobDieEvent", _onDie)
    _registerSystem()
    for entityId in serverApi.GetEngineActor() or {}:
        _track(entityId)


def _isCapOnCasing(ctx):
    return ctx.blockName == Conductors.ANDESITE_CASING and Conductors.capColor(ctx.handItemName or "") is not None


def _spawnFromCap(ctx):
    color = Conductors.capColor(ctx.handItemName or "")
    pos, dimensionId = tuple(int(v) for v in ctx.blockPos), ctx.dimensionId
    if color is None or not compFactory.CreateBlockInfo(levelId).SetBlockNew(pos, {"name": "minecraft:air", "aux": 0}, 0,
                                                                              dimensionId):
        return None
    entityId = spawn(pos, dimensionId, color)
    if entityId is None:
        return None
    if ctx.deployer:
        consume = getattr(ctx, "deployerConsume", None)
        if consume is not None:
            consume(1)
    elif compFactory.CreateGame(levelId).GetPlayerGameType(ctx.playerId) != _CREATIVE:
        _shrinkHeld(ctx.playerId)
    return True


def spawn(pos, dimensionId, color):
    entityId = LoaderSystem.getSystem().CreateEngineEntityByTypeStr(
        Conductors.CONDUCTOR, (pos[0] + 0.5, pos[1], pos[2] + 0.5), (0, 0), dimensionId)
    if not entityId:
        return None
    compFactory.CreateEntityDefinitions(entityId).SetVariant(int(color))
    compFactory.CreateExtraData(entityId).SetExtraData(COLOR_KEY, int(color))
    compFactory.CreateExtraData(entityId).SetExtraData(TARGET_KEY, list(pos))
    _track(entityId)
    return entityId


def _shrinkHeld(playerId):
    itemComp = compFactory.CreateItem(playerId)
    slot = itemComp.GetSelectSlotId()
    item = itemComp.GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.INVENTORY, slot)
    if item and item.get("count", 0) > 0:
        itemComp.SetInvItemNum(slot, int(item["count"]) - 1)


def _track(entityId):
    if compFactory.CreateEngineType(entityId).GetEngineTypeStr() != Conductors.CONDUCTOR:
        return
    _conductors[entityId] = {"lookedAt": False, "watching": None, "searchAfter": 0, "job": None}


def trackedConductors():
    return list(_conductors)


def jobOf(entityId):
    state = _conductors.get(entityId)
    if state is not None and state.get("job") is not None:
        return state["job"]
    value = compFactory.CreateEntityDefinitions(entityId).GetMarkVariant()
    job = value if isinstance(value, int) and 0 <= value < Conductors.JOBS else Conductors.JOB_REDSTONE_OPERATOR
    if state is not None:
        state["job"] = job
    return job


def setJob(entityId, job):
    compFactory.CreateEntityDefinitions(entityId).SetMarkVariant(int(job))
    state = _conductors.get(entityId)
    if state is None:
        return
    state["job"] = int(job)
    if job != Conductors.JOB_REDSTONE_OPERATOR:
        state["lookedAt"] = False
        _watch(entityId, state, None, None)


def _onAdded(args):
    if args.get("engineTypeStr") == Conductors.CONDUCTOR:
        _track(args.get("id"))


def _onRemoved(args):
    _conductors.pop(args.get("id"), None)


def _registerSystem():
    @registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)
    class RailwaysConductorSystem(System):
        requiredComponents = []

        def update(self, dt=0):
            _tick[0] += 1
            if _tick[0] % AI_INTERVAL:
                return
            for entityId in list(_conductors):
                if not compFactory.CreateGame(levelId).IsEntityAlive(entityId):
                    _conductors.pop(entityId, None)
                    continue
                tickConductor(entityId, _conductors[entityId], _tick[0])


def _pos(entityId):
    return compFactory.CreatePos(entityId).GetFootPos()


def _dimension(entityId):
    return compFactory.CreateDimension(entityId).GetEntityDimensionId()


def _blockName(pos, dimensionId):
    return (compFactory.CreateBlockInfo(levelId).GetBlockNew(tuple(pos), dimensionId) or {}).get("name")


CLIP_EPSILON = 1e-3


def firstBlockHit(dimensionId, start, end):
    d = [end[i] - start[i] for i in range(3)]
    length = math.sqrt(sum(v * v for v in d))
    if length < 1e-6:
        return None
    direction = tuple(v / length for v in d)
    hits = serverApi.getEntitiesOrBlockFromRay(dimensionId, tuple(start), direction, int(math.ceil(length)) + 1, False,
                                               serverApi.GetMinecraftEnum().RayFilterType.OnlyBlocks) or []
    for hit in hits:
        if hit.get("type") == "Block":
            hitPos = hit.get("hitPos") or end
            if math.sqrt(sum((hitPos[i] - start[i]) ** 2 for i in range(3))) < length - CLIP_EPSILON:
                return tuple(int(v) for v in hit.get("pos")), tuple(hitPos)
            return None
    return None


def _eye(entityId, foot):
    return foot[0], foot[1] + Conductors.EYE_HEIGHT, foot[2]


def _sightTo(dimensionId, eye, blockPos):
    corner = tuple(float(v) for v in blockPos)
    hit = firstBlockHit(dimensionId, eye, corner)
    if hit is None:
        back = [eye[i] - corner[i] for i in range(3)]
        axis = max(range(3), key=lambda i: abs(back[i]))
        return {0: (5, 4), 1: (1, 0), 2: (3, 2)}[axis][0 if back[axis] > 0 else 1]
    return _faceOf(hit[1], blockPos) if hit[0] == tuple(blockPos) else None


def _target(entityId):
    value = compFactory.CreateExtraData(entityId).GetExtraData(TARGET_KEY)
    return tuple(int(v) for v in value) if isinstance(value, (list, tuple)) and len(value) == 3 else None


def ponder(entityId, state, foot, dimensionId, tick):
    target = _target(entityId)
    if target is not None and Conductors.canReach(target, foot) and _blockName(target, dimensionId) in Conductors.USABLE:
        return target
    if tick < state.get("searchAfter", 0):
        return None
    eye = _eye(entityId, foot)
    footBlock = tuple(int(math.floor(v)) for v in foot)
    for candidate in Conductors.searchCandidates(footBlock):
        if _blockName(candidate, dimensionId) in Conductors.USABLE and _sightTo(dimensionId, eye, candidate) is not None:
            compFactory.CreateExtraData(entityId).SetExtraData(TARGET_KEY, list(candidate))
            return candidate
    state["searchAfter"] = tick + SEARCH_INTERVAL
    return None


def _watch(entityId, state, target, foot):
    watching = "block" if target is not None else "players"
    if state.get("watching") != watching:
        state["watching"] = watching
        compFactory.CreateEntityEvent(entityId).TriggerCustomEvent(
            entityId, EVENT_WATCH_BLOCK if target is not None else EVENT_WATCH_PLAYERS)
    if target is None:
        return
    eye = _eye(entityId, foot)
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    yaw = math.degrees(math.atan2(-dx, dz))
    pitch = -math.degrees(math.atan2(dy, math.sqrt(dx * dx + dz * dz)))
    compFactory.CreateRot(entityId).SetRot((pitch, yaw))


def pauseWatching(entityId):
    state = _conductors.get(entityId)
    if state is not None:
        state["watching"] = "block"
    compFactory.CreateEntityEvent(entityId).TriggerCustomEvent(entityId, EVENT_WATCH_BLOCK)


def resumeWatching(entityId):
    state = _conductors.get(entityId)
    if state is not None:
        state["watching"] = "players"
    compFactory.CreateEntityEvent(entityId).TriggerCustomEvent(entityId, EVENT_WATCH_PLAYERS)


def _helmet(playerId):
    item = compFactory.CreateItem(playerId).GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.ARMOR, 0)
    return (item or {}).get("newItemName")


def lookedAt(entityId, foot, dimensionId):
    color = compFactory.CreateExtraData(entityId).GetExtraData(COLOR_KEY)
    color = int(color) if isinstance(color, int) else Conductors.DEFAULT_COLOR
    eye = _eye(entityId, foot)
    game = compFactory.CreateGame(levelId)
    for playerId in serverApi.GetPlayerList() or []:
        if _dimension(playerId) != dimensionId or game.GetPlayerGameType(playerId) == 3:
            continue
        playerEye = compFactory.CreatePos(playerId).GetPos()
        if not playerEye:
            continue
        distanceSq = sum((eye[i] - playerEye[i]) ** 2 for i in range(3))
        if distanceSq > Conductors.LINE_OF_SIGHT_RANGE ** 2 or firstBlockHit(dimensionId, playerEye, eye) is not None:
            continue
        if distanceSq >= Conductors.LOOKED_AT_RANGE_SQ or not Conductors.helmetAllows(_helmet(playerId), color):
            return False
        rot = compFactory.CreateRot(playerId).GetRot()
        return bool(rot) and Conductors.isLookingAt(Conductors.viewVector(rot[0], rot[1]), playerEye, eye)
    return False


def press(entityId, target, foot, dimensionId):
    if target is None or not Conductors.canReach(target, foot) or _blockName(target, dimensionId) not in Conductors.USABLE:
        return False
    face = _sightTo(dimensionId, _eye(entityId, foot), target)
    if face is None:
        return False
    return compFactory.CreateGame(levelId).UseItemToPos(dict(Conductors.PRESS_ITEM), dimensionId, tuple(target),
                                                        face) is not None


def _faceOf(hitPos, blockPos):
    local = [hitPos[i] - blockPos[i] for i in range(3)]
    distances = [local[1], 1 - local[1], local[2], 1 - local[2], local[0], 1 - local[0]]
    return distances.index(min(distances))


def tickConductor(entityId, state, tick):
    if jobOf(entityId) != Conductors.JOB_REDSTONE_OPERATOR:
        return
    foot = _pos(entityId)
    if not foot:
        return
    dimensionId = _dimension(entityId)
    looked = lookedAt(entityId, foot, dimensionId)
    if looked and not state.get("lookedAt"):
        press(entityId, _target(entityId), foot, dimensionId)
    state["lookedAt"] = looked
    _watch(entityId, state, ponder(entityId, state, foot, dimensionId, tick), foot)


def refreshScheduleFlag(entityId):
    extra = compFactory.CreateExtraData(entityId)
    holding = bool(Whistles.readSchedules(extra.GetExtraData(Whistles.SCHEDULES_KEY)))
    skin = Conductors.flagSkin(holding, extra.GetExtraData(COLOR_KEY))
    compFactory.CreateEntityEvent(entityId).TriggerCustomEvent(entityId, Conductors.FLAG_EVENT % skin)


def _onInteract(args):
    entityId, playerId = args.get("interactEntityId"), args.get("playerId")
    if entityId not in _conductors:
        return
    item = args.get("itemDict") or {}
    health = compFactory.CreateAttr(entityId)
    attrs = serverApi.GetMinecraftEnum().AttrType
    action = Conductors.interaction(item.get("newItemName"), health.GetAttrValue(attrs.HEALTH),
                                    health.GetAttrMaxValue(attrs.HEALTH))
    if action is None:
        return
    kind, value = action
    if kind == "dye":
        compFactory.CreateExtraData(entityId).SetExtraData(COLOR_KEY, int(value))
        refreshScheduleFlag(entityId)
    else:
        health.SetAttrValue(attrs.HEALTH, health.GetAttrMaxValue(attrs.HEALTH))
    if compFactory.CreateGame(levelId).GetPlayerGameType(playerId) != _CREATIVE:
        _shrinkHeld(playerId)


def ridingTrain(entityId):
    seatId = compFactory.CreateRide(entityId).GetEntityRider()
    if not seatId or seatId == _NO_RIDE:
        return False
    for train in list(MANAGER.trains.values()):
        for carriage in train.carriages:
            if entityId in (seatRidersOf(carriage) or {}).values():
                return True
    return False


def _onDamage(args):
    entityId = args.get("entityId")
    if entityId not in _conductors:
        return
    if ridingTrain(entityId):
        args["damage"] = 0.0
        args["knock"] = False
        return
    attacker = args.get("srcId")
    held = None
    if attacker and attacker != "-1":
        held = (compFactory.CreateItem(attacker).GetEntityItem(serverApi.GetMinecraftEnum().ItemPosType.CARRIED, 0)
                or {}).get("newItemName")
    args["damage"] = Conductors.hurtDamage(args.get("damage", 0.0), args.get("cause"), held)


def _onDie(args):
    entityId = args.get("id")
    if entityId not in _conductors:
        return
    _conductors.pop(entityId, None)
    variant = compFactory.CreateEntityDefinitions(entityId).GetVariant()
    color = int(variant) if isinstance(variant, int) and 0 <= variant < len(Conductors.CAPS) else Conductors.DEFAULT_COLOR
    foot = _pos(entityId)
    if foot:
        LoaderSystem.getSystem().CreateEngineItemEntity({"newItemName": Conductors.CAPS[color], "count": 1},
                                                        _dimension(entityId), (foot[0], foot[1] + 0.5, foot[2]))
