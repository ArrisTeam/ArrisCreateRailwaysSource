# -*- coding: utf-8 -*-

from ..CreateSDK.DeployerStations import (assemble, components, edgePoint, enterAssemblyMode, exitAssemblyMode, isAssembling,
                                          tryDisassembleTrain, tryEnterAssemblyMode)
from ..CreateSDK.ServerInteractions import _registerHandler
from ..CreateSDK.ServerWorldAccess import ServerWorld
from ..CreateSDK.Whistles import STATION_BLOCK
from ..Shared import TrackCouplers

WRENCH = "create:wrench"
NAME_TAG = "minecraft:name_tag"
PRIORITY = 95
TRAIN_NAME_MAX = 35
_NBT_STRING = 8


def registerDeployerStations(ctx):
    _registerHandler(PRIORITY, _isDeployerStationUse, _deployerStationUse, True)


def _isDeployerStationUse(ctx):
    return bool(ctx.deployer) and ctx.blockName == STATION_BLOCK and ctx.handItemName in (WRENCH, NAME_TAG)


def _deployerStationUse(ctx):
    entity = ServerWorld().getEntityByPos(tuple(int(v) for v in ctx.blockPos), ctx.dimensionId)
    if entity is None:
        return True
    if ctx.handItemName == NAME_TAG:
        nameTag(ctx, entity)
    else:
        assembleOrDisassemble(ctx, entity)
    return True


def assembleOrDisassemble(ctx, entity):
    station = edgePoint(entity)
    if station is None:
        return
    _scomp, tcomp = components(entity)
    if station.getPresentTrain() is None:
        wasAssembling = isAssembling(entity)
        if wasAssembling or (tcomp is not None and tryEnterAssemblyMode(entity, tcomp)):
            assemble(entity, ctx.deployerOwner or None)
            if wasAssembling:
                exitAssemblyMode(entity)
        return
    if tryDisassembleTrain(entity, ctx.playerId):
        enterAssemblyMode(entity, ctx.playerId)


def customName(item):
    display = (((item or {}).get("userData") or {}).get("display") or {})
    name = display.get("Name")
    if isinstance(name, dict):
        name = name.get("__value__")
    name = TrackCouplers.trainName(name) if name is not None else None
    return name if isinstance(name, str) and name.strip() else None


def withCustomName(item, name):
    out = dict(item)
    userData = dict(out.get("userData") or {})
    display = dict(userData.get("display") or {})
    display["Name"] = {"__type__": _NBT_STRING, "__value__": name}
    userData["display"] = display
    out["userData"] = userData
    return out


def clipName(name):
    text = name.decode("utf-8") if isinstance(name, bytes) else name
    text = text.strip()[:TRAIN_NAME_MAX]
    if not text:
        return None
    return TrackCouplers.trainName(text)


def nameTag(ctx, entity):
    station = edgePoint(entity)
    train = station.getPresentTrain() if station is not None else None
    if train is None:
        return
    item = ctx.handItem or {}
    named = customName(item)
    if named is not None:
        name = clipName(named)
        if name is not None and name != TrackCouplers.trainName(train.name):
            train.name = name
        return
    count = int(item.get("count", 1) or 1)
    if ctx.deployerConsume is None or ctx.deployerGive is None:
        return
    ctx.deployerConsume(count)
    ctx.deployerGive(withCustomName(dict(item, count=count), TrackCouplers.trainName(train.name)))
