# -*- coding: utf-8 -*-

from ..CreateSDK.Copycats import addShape
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.ServerInteractions import _registerHandler
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Conductors, ConductorVents
from .Configs import option
from .Conductors import blockUnderClick, trackedConductors

compFactory = serverApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 548
USE_PRIORITY = 70
_NO_RIDE = "-1"
IDLE_POLL = 2
IDLE_RECHECK = 20
RIDING_RECHECK = 10
_cooldowns = {}
_idle = {}
_tick = [0]


def registerConductorVents(ctx):
    addShape(ConductorVents.VENT, states=ConductorVents.SHAPE_STATES)
    _registerHandler(USE_PRIORITY, _isDisguisedUse, _disguisedUse)
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysConductorVentSystem)


def _blockName(pos, dimensionId):
    return (compFactory.CreateBlockInfo(levelId).GetBlockNew(tuple(pos), dimensionId) or {}).get("name")


def _ventAt(dimensionId):
    return lambda pos: ConductorVents.isVent(_blockName(pos, dimensionId))


def _airAt(dimensionId):
    return lambda pos: _blockName(pos, dimensionId) in (None, ConductorVents.AIR)


def _dimension(entityId):
    return compFactory.CreateDimension(entityId).GetEntityDimensionId()


def exitOf(dimensionId, ventPos, direction):
    target = ConductorVents.teleportTarget(_ventAt(dimensionId), _airAt(dimensionId), tuple(ventPos), direction,
                                           option("maxConductorVentLength"))
    return None if target is None else ConductorVents.landing(target, _airAt(dimensionId))


def bodyCandidates(dimensionId):
    """Only offer live, unmounted conductors to the local vent graph."""
    for actor in trackedConductors():
        if _cooldowns.get(actor, 0) > 0 or _dimension(actor) != dimensionId:
            continue
        rider = compFactory.CreateRide(actor).GetEntityRider()
        if rider not in (None, '', -1, _NO_RIDE):
            continue
        foot = compFactory.CreatePos(actor).GetFootPos()
        if foot:
            velocity = compFactory.CreateActorMotion(actor).GetMotion()
            yield actor, tuple(foot), velocity or (0., 0., 0.)


def moveOnBody(actor, position):
    """Share cooldown and idle tracking with native terrain vents."""
    if actor not in trackedConductors() or _cooldowns.get(actor, 0) > 0:
        return False
    if compFactory.CreatePos(actor).SetFootPos(tuple(position)) is False:
        return False
    _cooldowns[actor] = ConductorVents.COOLDOWN
    _idle.pop(actor, None)
    return True


def teleportConductor(conductorId, ventPos, direction=None):
    moved = False
    if direction is not None or _cooldowns.get(conductorId, 0) <= 0:
        moved = _teleport(conductorId, ventPos, direction)
    _cooldowns[conductorId] = ConductorVents.COOLDOWN
    return moved


def _teleport(conductorId, ventPos, direction):
    foot = compFactory.CreatePos(conductorId).GetFootPos()
    if not foot:
        return False
    if direction is None:
        standing = tuple(int(v // 1) for v in foot)
        direction = ConductorVents.entryDirection(standing, ventPos)
    end = exitOf(_dimension(conductorId), ventPos, direction)
    if end is None:
        return False
    compFactory.CreatePos(conductorId).SetFootPos((end[0] + 0.5, float(end[1]), end[2] + 0.5))
    return True


class RailwaysConductorVentSystem(System):
    requiredComponents = []

    def update(self, dt=0):
        _tick[0] += 1
        tracked = trackedConductors()
        present = set(tracked)
        for table in (_cooldowns, _idle):
            for conductorId in [known for known in table if known not in present]:
                del table[conductorId]
        for conductorId in _cooldowns:
            if _cooldowns[conductorId] > 0:
                _cooldowns[conductorId] -= 1
        for index, conductorId in enumerate(tracked):
            if _due(conductorId, index):
                checkConductor(conductorId)


def _due(conductorId, index):
    if conductorId not in _idle:
        return True
    foot, until = _idle[conductorId]
    return _tick[0] >= until if foot is None else (_tick[0] + index) % IDLE_POLL == 0


def checkConductor(conductorId):
    foot = compFactory.CreatePos(conductorId).GetFootPos()
    if not foot:
        return
    foot = tuple(foot)
    idle = _idle.pop(conductorId, None)
    if idle is not None and idle[0] == foot and _tick[0] < idle[1]:
        _idle[conductorId] = idle
        return
    mount = compFactory.CreateRide(conductorId).GetEntityRider()
    if mount and mount != _NO_RIDE:
        _idle[conductorId] = (None, _tick[0] + RIDING_RECHECK)
        return
    dimensionId = _dimension(conductorId)
    touched = ConductorVents.touchedVents(foot, _ventAt(dimensionId), Conductors.WIDTH, Conductors.HEIGHT)
    if not touched:
        _idle[conductorId] = (foot, _tick[0] + IDLE_RECHECK)
        return
    motion = compFactory.CreateActorMotion(conductorId).GetMotion() or (0.0, 0.0, 0.0)
    for cell, normal in touched:
        if ConductorVents.pushesInto(normal, motion):
            teleportConductor(conductorId, cell)


def _helmet(playerId):
    return compFactory.CreateItem(playerId).GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.ARMOR, 0, True)


def _isDisguisedUse(ctx):
    return not ctx.deployer and ConductorVents.isVent(ctx.blockName) and ConductorVents.isDisguised(_helmet(ctx.playerId))


def _disguisedUse(ctx):
    direction = ConductorVents.faceDirection(ctx.clickedFace)
    if direction is None or not ConductorVents.isVent(blockUnderClick(ctx)):
        return False
    end = exitOf(ctx.dimensionId, tuple(int(v) for v in ctx.blockPos), direction)
    if end is None:
        return False
    compFactory.CreatePos(ctx.playerId).SetFootPos((end[0] + 0.5, float(end[1]), end[2] + 0.5))
    return True
