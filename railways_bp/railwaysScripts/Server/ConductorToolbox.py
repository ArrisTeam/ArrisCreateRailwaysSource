# -*- coding: utf-8 -*-

import random

from ..ArrisKit.Server.PlayerItems import giveItemToPlayer
from ..CreateSDK.ConductorToolbox import (ENTITY_TOOLBOX_SCREEN, addSeatItemHandler, dismount, forget, get, isShifting,
                                          itemOf, linkedPlayersOf, mount, openCountOf, openListeners, restore, uidOf)
from ..CreateSDK.Ecs import System, registerSystem
from ..QuModLibs.Server import levelId, serverApi
from ..QuModLibs.Systems.Loader.Server import LoaderSystem
from ..Shared import ConductorToolbox, Conductors
from .ConductorSpy import viewerOf
from .Conductors import _shrinkHeld, jobOf, setJob, trackedConductors
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 547
GRACE_TICKS = 40
PATH_ITERATIONS = 200
_SPECTATOR = 6

_lastSeen = {}
_pending = {}
_targets = {}
_tick = [0]


def registerConductorToolbox(ctx):
    listenServerEvent("PlayerDoInteractServerEvent", _onInteract)
    listenServerEvent("AddEntityServerEvent", _onAdded)
    listenServerEvent("EntityRemoveEvent", _onRemoved)
    listenServerEvent("MobDieEvent", _onDie)
    for toolbox in ConductorToolbox.TOOLBOXES:
        addSeatItemHandler(toolbox, _onSeatItem)
    openListeners.append(_onOpenCount)
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysConductorToolboxSystem)
    for entityId in trackedConductors():
        _restore(entityId)


def carrying(entityId):
    return bool(entityId) and (uidOf(entityId) is not None or restore(entityId) is not None)


def _restore(entityId):
    _pending.pop(entityId, None)
    if restore(entityId) is None and jobOf(entityId) == Conductors.JOB_TOOLBOX_CARRIER:
        setJob(entityId, Conductors.JOB_REDSTONE_OPERATOR)
    _syncLook(entityId)


def _noteCarrier(entityId):
    foot = _foot(entityId)
    if foot:
        _lastSeen[entityId] = (tuple(foot), _dimension(entityId))


def _syncLook(entityId):
    attrs = compFactory.CreateModAttr(entityId)
    held = get(uidOf(entityId)) if uidOf(entityId) is not None else None
    attrs.SetAttr(ConductorToolbox.ATTR_COLOR, ConductorToolbox.colorOf(held.block) if held is not None else -1)
    attrs.SetAttr(ConductorToolbox.ATTR_OPEN, openCountOf(entityId) if held is not None else 0)
    if held is not None:
        _noteCarrier(entityId)
    else:
        _lastSeen.pop(entityId, None)


def _onOpenCount(entityId, uid, count):
    if entityId in trackedConductors():
        compFactory.CreateModAttr(entityId).SetAttr(ConductorToolbox.ATTR_OPEN, int(count))


def _carried(playerId):
    return compFactory.CreateItem(playerId).GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.CARRIED, 0, True) or {}


def _onInteract(args):
    entityId, playerId = args.get("interactEntityId"), args.get("playerId")
    if not entityId or not playerId or args.get("cancel") or entityId not in trackedConductors():
        return
    if interact(playerId, entityId, _carried(playerId)):
        args["cancel"] = True


def _onSeatItem(playerId, train, carriage, seatIndex, riderId):
    return riderId in trackedConductors() and interact(playerId, riderId, _carried(playerId))


def interact(playerId, entityId, item):
    action = ConductorToolbox.interaction(jobOf(entityId), carrying(entityId), item.get("newItemName"),
                                          bool(isShifting(playerId)), Conductors.JOB_REDSTONE_OPERATOR)
    if action == ConductorToolbox.EQUIP:
        if mount(entityId, item) is None:
            return False
        _shrinkHeld(playerId)
        setJob(entityId, Conductors.JOB_TOOLBOX_CARRIER)
        _syncLook(entityId)
    elif action == ConductorToolbox.TAKE_BACK:
        toolbox = dismount(entityId)
        setJob(entityId, Conductors.JOB_REDSTONE_OPERATOR)
        _targets.pop(entityId, None)
        _syncLook(entityId)
        if toolbox is not None:
            _giveToHand(playerId, toolbox)
    elif action == ConductorToolbox.OPEN:
        _openScreen(playerId, entityId)
    else:
        return False
    return True


def _giveToHand(playerId, item):
    if not compFactory.CreateItem(playerId).SpawnItemToPlayerCarried(item, playerId):
        giveItemToPlayer(playerId, item, compFactory.CreateDimension(playerId).GetEntityDimensionId())


def _openScreen(playerId, entityId):
    if not ENTITY_TOOLBOX_SCREEN:
        return
    from ..CreateSDK.ConductorToolboxScreen import openToolboxScreen

    openToolboxScreen(playerId, entityId)


def _onAdded(args):
    entityId = args.get("id")
    if args.get("engineTypeStr") == Conductors.CONDUCTOR and entityId:
        _restore(entityId)


def _foot(entityId):
    return compFactory.CreatePos(entityId).GetFootPos()


def _dimension(entityId):
    return compFactory.CreateDimension(entityId).GetEntityDimensionId()


def _mobLoot():
    rules = compFactory.CreateGame(levelId).GetGameRulesInfoServer() or {}
    return bool((rules.get("option_info") or {}).get("mob_loot", True))


def _spawn(item, pos, dimensionId):
    LoaderSystem.getSystem().CreateEngineItemEntity(item, dimensionId, (pos[0], pos[1] + 0.5, pos[2]))


def _onDie(args):
    entityId = args.get("id")
    if not entityId or compFactory.CreateEngineType(entityId).GetEngineTypeStr() != Conductors.CONDUCTOR:
        return
    if not carrying(entityId):
        return
    foot, dimensionId = _foot(entityId), _dimension(entityId)
    toolbox = dismount(entityId)
    _targets.pop(entityId, None)
    _lastSeen.pop(entityId, None)
    if toolbox is not None and foot and _mobLoot():
        _spawn(toolbox, foot, dimensionId)


def _onRemoved(args):
    entityId = args.get("id")
    if entityId not in _lastSeen or uidOf(entityId) is None:
        return
    toolbox = itemOf(entityId)
    foot = _foot(entityId)
    seen = (tuple(foot), _dimension(entityId)) if foot else _lastSeen[entityId]
    del _lastSeen[entityId]
    forget(entityId)
    _targets.pop(entityId, None)
    if toolbox is not None:
        _pending[entityId] = (toolbox, seen[0], seen[1], _tick[0] + GRACE_TICKS)


def _settlePending():
    for entityId, (toolbox, pos, dimensionId, due) in list(_pending.items()):
        if compFactory.CreateGame(levelId).IsEntityAlive(entityId):
            del _pending[entityId]
        elif _tick[0] >= due:
            del _pending[entityId]
            block = tuple(int(v // 1) for v in pos)
            if compFactory.CreateChunkSource(levelId).CheckChunkState(dimensionId, block):
                _spawn(toolbox, pos, dimensionId)


def _pickTarget(entityId, dimensionId):
    target = _targets.get(entityId)
    players = [player for player in linkedPlayersOf(entityId)
               if _dimension(player) == dimensionId and compFactory.CreateGame(levelId).IsEntityAlive(player)
               and compFactory.CreateGame(levelId).GetPlayerGameType(player) != _SPECTATOR]
    if target in players:
        return target
    if not players:
        return None
    target = random.choice(players)
    _targets[entityId] = target
    return target


def follow(entityId, foot, dimensionId):
    if jobOf(entityId) != Conductors.JOB_TOOLBOX_CARRIER or viewerOf(entityId) is not None:
        _stop(entityId, foot)
        return
    target = _pickTarget(entityId, dimensionId)
    goal = _foot(target) if target is not None else None
    if not goal:
        _stop(entityId, foot)
        return
    distanceSq = sum((goal[axis] - foot[axis]) ** 2 for axis in range(3))
    if ConductorToolbox.shouldFollow(distanceSq):
        compFactory.CreateMoveTo(entityId).SetMoveSetting(tuple(goal), ConductorToolbox.FOLLOW_SPEED, PATH_ITERATIONS)
    else:
        _halt(entityId, foot)


def _halt(entityId, foot):
    compFactory.CreateMoveTo(entityId).SetMoveSetting(tuple(foot), ConductorToolbox.FOLLOW_SPEED, PATH_ITERATIONS)


def _stop(entityId, foot):
    if _targets.pop(entityId, None) is not None:
        _halt(entityId, foot)


class RailwaysConductorToolboxSystem(System):
    requiredComponents = []

    def update(self, dt=0):
        _tick[0] += 1
        if _pending:
            _settlePending()
        if _tick[0] % ConductorToolbox.FOLLOW_INTERVAL:
            return
        for entityId in list(_lastSeen):
            if uidOf(entityId) is None:
                del _lastSeen[entityId]
                continue
            foot = _foot(entityId)
            if not foot:
                continue
            dimensionId = _dimension(entityId)
            _lastSeen[entityId] = (tuple(foot), dimensionId)
            follow(entityId, foot, dimensionId)
