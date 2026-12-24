# -*- coding: utf-8 -*-

import uuid

from ..ArrisKit.Server.Cooldown import checkCooldown
from ..ArrisKit.Server.PlayerItems import giveItemToPlayer
from ..ArrisKit.Server.WorldFx import playWorldSound
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Replaceable import isReplaceableName
from ..CreateSDK.ServerInteractions import _registerHandler
from ..CreateSDK.ServerWorldAccess import ServerWorld
from ..CreateSDK.Whistles import (MANAGER, MESSAGES, STATION_BLOCK, _lookVec, _tip, addSeatItemHandler, getNearestTrackAxis,
                                  getShapeAt, isShifting, makeScheduleItem, newEntry, newInstruction, newSchedule,
                                  playControllerClickSound, playDenySound, seatRidersOf, withGraphLocation)
from ..CreateSDK.Wrenching import mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..QuModLibs.Systems.Loader.Server import LoaderSystem
from ..Shared import Conductors, Whistles
from ..Shared.WhistleEcs import COMPONENT, STATION_POINT
from .Configs import option
from .Conductors import mobLoot, refreshScheduleFlag
from .EventListen import listenServerEvent
from .HandSwing import swing

compFactory = serverApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 41
DEPLOYER_PRIORITY = 90
USE_COOLDOWN = 0.25
COLOR_KEY = "railways:color"
_AIR = "minecraft:air"
_pending = {}
_tick = [0]


def registerWhistlesServer(ctx):
    addSeatItemHandler(Whistles.ITEM, bindSeated)
    listenServerEvent("ServerItemUseOnEvent", _onItemUseOn)
    listenServerEvent("PlayerDoInteractServerEvent", _onInteract)
    listenServerEvent("MobDieEvent", _onDie)
    _registerHandler(DEPLOYER_PRIORITY, _isDeployerCall, _deployerCall, True)
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysWhistleSystem)


def _engineType(entityId):
    typeComp = compFactory.CreateEngineType(entityId)
    return typeComp.GetEngineTypeStr() if typeComp else None


def isConductor(entityId):
    return bool(entityId) and _engineType(entityId) == Conductors.CONDUCTOR


def conductorKey(entityId, create=True):
    extra = compFactory.CreateExtraData(entityId)
    key = extra.GetExtraData(Whistles.CONDUCTOR_KEY)
    if not key and create:
        key = uuid.uuid4().hex
        extra.SetExtraData(Whistles.CONDUCTOR_KEY, key)
    return str(key) if key else None


def _colorOf(entityId):
    color = compFactory.CreateExtraData(entityId).GetExtraData(COLOR_KEY)
    if isinstance(color, int) and 0 <= color < len(Conductors.CAPS):
        return color
    variant = compFactory.CreateEntityDefinitions(entityId).GetVariant()
    return variant if isinstance(variant, int) and 0 <= variant < len(Conductors.CAPS) else Conductors.DEFAULT_COLOR


def _carried(playerId):
    item = compFactory.CreateItem(playerId).GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.CARRIED, 0, True)
    return item if item and item.get("newItemName") else None


def _creative(playerId):
    return compFactory.CreateGame(levelId).GetPlayerGameType(playerId) == 1


def _pos(entityId):
    return compFactory.CreatePos(entityId).GetFootPos()


def _dimension(entityId):
    return compFactory.CreateDimension(entityId).GetEntityDimensionId()


def bindSeated(playerId, train, carriage, seatIndex, riderId):
    if not isConductor(riderId):
        return False
    from .ConductorToolbox import carrying, interact

    if carrying(riderId):
        return interact(playerId, riderId, _carried(playerId) or {})
    return bind(playerId, train, riderId)


def bind(playerId, train, conductorId):
    item = _carried(playerId)
    if item is None or item.get("newItemName") != Whistles.ITEM:
        return False
    if option("mustOwnBoundTrain") and not _owns(train, playerId):
        _tip(playerId, "§c" + Whistles.text("not_owner"))
        return True
    compFactory.CreateItem(playerId).SpawnItemToPlayerCarried(boundWhistle(item, train, conductorId), playerId)
    _tip(playerId, Whistles.text("set"))
    ringBell(conductorId)
    return True


def boundWhistle(item, train, conductorId):
    binding = {"train": str(train.id), "conductor": conductorKey(conductorId), "color": _colorOf(conductorId)}
    return Whistles.withBinding(item, binding, train.name)


def ringBell(conductorId):
    foot = _pos(conductorId)
    if foot:
        playWorldSound(Whistles.BELL_SOUND, foot, _dimension(conductorId), 0.5, 1.1)


def trainRidden(entityId):
    for train in list(MANAGER.trains.values()):
        for carriage in train.carriages:
            riders = seatRidersOf(carriage)
            if riders and entityId in riders.values():
                return train
    return None


def _onInteract(args):
    entityId, playerId = args.get("interactEntityId"), args.get("playerId")
    if not entityId or not playerId or args.get("cancel") or not isConductor(entityId):
        return
    from .ConductorToolbox import carrying

    if carrying(entityId):
        return
    item = args.get("itemDict") or {}
    name = item.get("newItemName")
    if name == Whistles.ITEM:
        train = trainRidden(entityId)
        if train is not None and bind(playerId, train, entityId):
            args["cancel"] = True
    elif not name or name == _AIR:
        if returnHeldSchedules(entityId, playerId):
            args["cancel"] = True


def heldSchedules(entityId):
    return Whistles.readSchedules(compFactory.CreateExtraData(entityId).GetExtraData(Whistles.SCHEDULES_KEY))


def holdSchedule(entityId, schedule):
    held = heldSchedules(entityId)
    held.append(schedule)
    compFactory.CreateExtraData(entityId).SetExtraData(Whistles.SCHEDULES_KEY, Whistles.writeSchedules(held))
    refreshScheduleFlag(entityId)


def takeHeldSchedules(entityId):
    items = [makeScheduleItem(schedule) for schedule in heldSchedules(entityId)]
    if items:
        compFactory.CreateExtraData(entityId).CleanExtraData(Whistles.SCHEDULES_KEY)
        refreshScheduleFlag(entityId)
    return items


def returnHeldSchedules(entityId, playerId):
    items = takeHeldSchedules(entityId)
    for item in items:
        giveItemToPlayer(playerId, item, _dimension(playerId))
    return bool(items)


def _onDie(args):
    entityId = args.get("id")
    if not isConductor(entityId):
        return
    foot = _pos(entityId)
    schedules = heldSchedules(entityId)
    if not foot or not schedules:
        return
    compFactory.CreateExtraData(entityId).CleanExtraData(Whistles.SCHEDULES_KEY)
    for schedule in schedules if mobLoot() else ():
        LoaderSystem.getSystem().CreateEngineItemEntity(makeScheduleItem(schedule), _dimension(entityId),
                                                        (foot[0], foot[1] + 0.5, foot[2]))


def liveConductor(key):
    for train in list(MANAGER.trains.values()):
        for carriage in train.carriages:
            for riderId in (seatRidersOf(carriage) or {}).values():
                if isConductor(riderId) and conductorKey(riderId, create=False) == key:
                    return riderId
    return None


def _onItemUseOn(args):
    if args.get("ret") or (args.get("itemDict") or {}).get("newItemName") != Whistles.ITEM:
        return
    playerId = args.get("entityId")
    item = _carried(playerId) if playerId else None
    if item is None or item.get("newItemName") != Whistles.ITEM or not mayBuild(serverApi, playerId):
        return
    dimensionId = int(args.get("dimensionId", 0) or 0)
    pos = (int(args.get("x", 0)), int(args.get("y", 0)), int(args.get("z", 0)))
    if isShifting(playerId):
        if Whistles.bindingOf(item) is not None:
            args["ret"] = True
            compFactory.CreateItem(playerId).SpawnItemToPlayerCarried(Whistles.cleared(item), playerId)
            _tip(playerId, Whistles.text("clear"))
            playControllerClickSound(pos, 0.5, dimensionId=dimensionId)
            swing(playerId)
        return
    station = args.get("blockName") == STATION_BLOCK
    shape = None if station else getShapeAt(dimensionId, pos)
    if not station and shape is None:
        return
    args["ret"] = True
    if not checkCooldown(playerId, "railways_whistle", USE_COOLDOWN):
        return
    playWorldSound(Whistles.WHISTLE_SOUND, (pos[0] + 0.5, pos[1] + 0.5, pos[2] + 0.5), dimensionId, 0.3, 1.0)
    if Whistles.bindingOf(item) is not None:
        swing(playerId)
    blow(playerId, item, dimensionId, pos, shape)


def _fail(playerId, reason):
    _tip(playerId, Whistles.failure(reason))
    return None


def resolveTrain(binding):
    key = binding["conductor"]
    bound = MANAGER.trains.get(binding["train"])
    if bound is not None and _drives(bound, key):
        return bound, None
    for train in list(MANAGER.trains.values()):
        if train is not bound and _drives(train, key):
            return train, None
    return None, ("train_missing" if bound is None else "conductor_missing")


def _drives(train, key):
    return any(key in (carriage.extras.get(Whistles.CONDUCTORS_KEY) or ()) for carriage in train.carriages)


def blow(playerId, item, dimensionId, pos, shape):
    binding = Whistles.bindingOf(item)
    if binding is None:
        return _fail(playerId, "not_bound")
    train, reason = resolveTrain(binding)
    if train is None:
        return _fail(playerId, reason)
    if ownerOnly(train) and not _owns(train, playerId):
        return _fail(playerId, "not_owner")
    if shape is not None:
        stationName = _plantFlag(playerId, dimensionId, pos, shape, binding["color"])
    else:
        stationName = _stationName(dimensionId, pos)
    if not stationName:
        return None
    _takeOldSchedule(train, binding["conductor"], playerId)
    _tip(playerId, Whistles.text("success"))
    playControllerClickSound(pos, 1.0, dimensionId=dimensionId)
    callTrain(train, stationName)
    return train


def _plantFlag(playerId, dimensionId, pos, shape, color):
    _axis, front = getNearestTrackAxis(shape, _lookVec(playerId))
    feedback, _location = withGraphLocation(MANAGER, dimensionId, pos, front, None, STATION_POINT)
    if feedback is not None:
        _tip(playerId, MESSAGES.get(feedback, feedback))
        playDenySound(pos, dimensionId=dimensionId, volume=0.5)
        return None
    blockInfo = compFactory.CreateBlockInfo(levelId)
    target = None
    for candidate in Whistles.placeCandidates(pos):
        name = (blockInfo.GetBlockNew(candidate, dimensionId) or {}).get("name")
        if name == _AIR or isReplaceableName(name):
            target = candidate
            break
    if target is None:
        return _fail(playerId, "no_space")
    aux = compFactory.CreateBlockState(levelId).GetBlockAuxValueFromStates(Whistles.FLAG, {Whistles.STATE_COLOR: color})
    blockInfo.SetBlockNew(target, {"name": Whistles.FLAG, "aux": int(aux or 0)}, 0, dimensionId)
    _pending[(dimensionId, target)] = ((pos[0] - target[0], pos[1] - target[1], pos[2] - target[2]), bool(front))
    return Whistles.flagName(target)


def _stationName(dimensionId, pos):
    entity = ServerWorld().getEntityByPos(pos, dimensionId)
    system = ServerWorld().getSystem("TrackTargetSystem")
    point = system.edgePointOf(entity) if system is not None and entity is not None else None
    return point.name if point is not None else None


def _takeOldSchedule(train, key, playerId, dropAt=None, give=None):
    runtime = train.runtime
    if runtime.getSchedule() is None or runtime.isAutoSchedule:
        return
    schedule = runtime.returnSchedule()
    if schedule is None:
        return
    conductorId = liveConductor(key)
    if conductorId is not None:
        holdSchedule(conductorId, schedule)
        return
    item = makeScheduleItem(schedule)
    if give is not None and give(item):
        return
    if dropAt is not None:
        LoaderSystem.getSystem().CreateEngineItemEntity(item, dropAt[0], dropAt[1])
    else:
        giveItemToPlayer(playerId, item, _dimension(playerId))


def _isDeployerCall(ctx):
    return bool(ctx.deployer) and ctx.handItemName == Whistles.ITEM and ctx.blockName == STATION_BLOCK


def _deployerCall(ctx):
    pos = tuple(int(v) for v in ctx.blockPos)
    entity = ServerWorld().getEntityByPos(pos, ctx.dimensionId)
    system = ServerWorld().getSystem("TrackTargetSystem")
    point = system.edgePointOf(entity) if system is not None and entity is not None else None
    if point is None:
        return True
    item = ctx.handItem or {}
    present = point.getPresentTrain()
    if present is not None:
        item = _bindToPresent(ctx, item, present)
    binding = Whistles.bindingOf(item)
    train = MANAGER.trains.get(binding["train"]) if binding is not None else None
    if train is None:
        return True
    playWorldSound(Whistles.WHISTLE_SOUND, (pos[0] + 0.5, pos[1] + 0.5, pos[2] + 0.5), ctx.dimensionId, 0.3, 1.0)
    if not _drives(train, binding["conductor"]) or ownerOnly(train):
        return True
    _takeOldSchedule(train, binding["conductor"], None, (ctx.dimensionId, (pos[0] + 0.5, pos[1] + 1.0, pos[2] + 0.5)),
                     give=ctx.deployerGive)
    playControllerClickSound(pos, 1.0, dimensionId=ctx.dimensionId)
    callTrain(train, point.name)
    return True


def _bindToPresent(ctx, item, train):
    conductorId = firstConductor(train)
    if conductorId is None:
        return item
    bound = boundWhistle(item, train, conductorId)
    if ctx.deployerConsume is not None and ctx.deployerGive is not None:
        ctx.deployerConsume(int(item.get("count", 1) or 1))
        ctx.deployerGive(bound)
    return bound


def firstConductor(train):
    for carriage in train.carriages:
        riders = seatRidersOf(carriage) or {}
        for index in sorted(riders):
            if isConductor(riders[index]):
                return riders[index]
    return None


def _owns(train, playerId):
    return str(getattr(train, "owner", "")) == str(playerId)


def ownerOnly(train):
    runtime = train.runtime
    return bool(option("mustOwnBoundTrain")) and runtime.getSchedule() is not None and not runtime.completed \
        and not runtime.isAutoSchedule


def callTrain(train, stationName):
    entry = newEntry(newInstruction("destination"))
    entry["instruction"]["data"]["Text"] = stationName
    entry["conditions"][0][0]["data"]["Value"] = 0
    schedule = newSchedule()
    schedule["entries"] = [entry]
    schedule["cyclic"] = False
    train.runtime.discardSchedule()
    train.runtime.setSchedule(schedule, True)
    train.runtime.cooldown = Whistles.RUNTIME_COOLDOWN


def _settlePending():
    world = ServerWorld()
    for key in list(_pending):
        dimensionId, pos = key
        name = (compFactory.CreateBlockInfo(levelId).GetBlockNew(pos, dimensionId) or {}).get("name")
        if name != Whistles.FLAG:
            _pending.pop(key, None)
            continue
        entity = world.getEntityByPos(pos, dimensionId)
        comp = entity.getComponent("TrackTargetComponent") if entity is not None else None
        if comp is None:
            continue
        offset, front = _pending.pop(key)
        comp.pointType = STATION_POINT
        comp.targetTrack = list(offset)
        comp.targetDirection = front


def tickFlag(entity, lazy):
    flag = entity.getComponent(COMPONENT)
    system = ServerWorld().getSystem("TrackTargetSystem")
    point = system.edgePointOf(entity) if system is not None else None
    name = Whistles.flagName(entity.blockPos)
    if point is not None and (lazy or not flag.named):
        point.name = name
        flag.named = True
    if not lazy:
        return
    if not flag.tickedOnce:
        flag.tickedOnce = True
        return
    keep, finished = Whistles.flagVerdict(list(MANAGER.trains.values()), name)
    for train in finished:
        train.runtime.discardSchedule()
    if not keep:
        compFactory.CreateBlockInfo(levelId).SetBlockNew(tuple(entity.blockPos), {"name": _AIR, "aux": 0}, 0,
                                                         entity.dimensionId)


def _seatsUnsettled(carriage):
    return bool(carriage.serialisedPassengers or carriage.mountingPassengers or carriage.portalPlayers
                or carriage.presentInMultipleDimensions())


def scanConductors(trains):
    for train in trains:
        for carriage in train.carriages:
            if _seatsUnsettled(carriage):
                continue
            riders = seatRidersOf(carriage)
            if riders is None:
                continue
            keys = Whistles.controllingKeys((carriage.contraption or {}).get("conductorSeats"), riders,
                                            lambda riderId: conductorKey(riderId) if isConductor(riderId) else None)
            if keys:
                carriage.extras[Whistles.CONDUCTORS_KEY] = keys
            else:
                carriage.extras.pop(Whistles.CONDUCTORS_KEY, None)


class RailwaysWhistleSystem(System):
    requiredComponents = [COMPONENT]

    def update(self, dt=0):
        _tick[0] += 1
        if _pending:
            _settlePending()
        for entity in list(self._matchedEntities):
            if entity.active:
                tickFlag(entity, (_tick[0] + hash(entity.id)) % Whistles.FLAG_TICKS == 0)
        if _tick[0] % Whistles.SCAN_TICKS == 0:
            scanConductors(list(MANAGER.trains.values()))
