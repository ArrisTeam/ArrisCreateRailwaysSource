# -*- coding: utf-8 -*-

import math
import random
import re

from ..ArrisKit.Server.PlayerItems import giveItemToPlayer
from ..CreateSDK.ServerInteractions import _registerHandler
from ..CreateSDK.TrackCasing import ANDESITE, isTrackBlock, trackTypeOf
from ..CreateSDK.TrackCasingServer import (curvesAt, getCasing, getCurveByKey, getCurveCasing, getMaterialAt, getShapeAt,
                                           onCasingChangedHooks, setCasing, setCurveCasing, setTrackVisitHook)
from ..QuModLibs.Server import AllowCall, InjectHttpPlayerId, levelId, serverApi
from ..Shared import TrackCasing
from .Configs import option

compFactory = serverApi.GetEngineCompFactory()
COLLISION = "railways:casing_collision"
_AIR = {"name": "minecraft:air", "aux": 0}
_CREATIVE, _ADVENTURE = 1, 2
_CARRIED = serverApi.GetMinecraftEnum().ItemPosType.CARRIED
_CURVE_KEY = re.compile(r"^-?\d{1,8},-?\d{1,4},-?\d{1,8}\|-?\d{1,8},-?\d{1,4},-?\d{1,8}$")
_CURVE_RANGE = 64.0
_SNOW_INTERVAL = 1.0
_SNOW_SAMPLES = 32
_SNOW_RADIUS = 48
_SNOW_TEMPERATURE = 0.15
_OVERWORLD = 0


def registerTrackCasing(ctx):
    from ..CreateSDK.TrainServer import MODE_USE, rpcEndpoint

    _registerHandler(0, _isCasingUse, _onCasingUse, True)
    onCasingChangedHooks.append(onCasingChanged)
    setTrackVisitHook(onRollerVisit)
    compFactory.CreateGame(levelId).AddRepeatedTimer(_SNOW_INTERVAL, snowTick)

    @rpcEndpoint(modes=MODE_USE, values=validCurveKey, channel=(AllowCall, InjectHttpPlayerId))
    def RailwaysReqCurveCasing(playerId, key):
        useOnCurve(playerId, str(key))


def validCurveKey(key):
    return isinstance(key, (type(""), type(u""))) and _CURVE_KEY.match(key) is not None


def _pos(ctx):
    return int(ctx.blockPos[0]), int(ctx.blockPos[1]), int(ctx.blockPos[2])


def gaugeAt(dimensionId, pos):
    return TrackCasing.gaugeOfType(trackTypeOf(getMaterialAt(dimensionId, pos) or ANDESITE))


def _gameType(playerId):
    return compFactory.CreateGame(levelId).GetPlayerGameType(playerId)


def _isCasingUse(ctx):
    if not isTrackBlock(ctx.blockName):
        return False
    held = ctx.handItemName or ""
    if held:
        return not ctx.sneaking and TrackCasing.isCasingBlock(held)
    return getCasing(ctx.dimensionId, _pos(ctx)) is not None


def _onCasingUse(ctx):
    if not ctx.deployer and _gameType(ctx.playerId) == _ADVENTURE:
        return None
    pos = _pos(ctx)
    shape = getShapeAt(ctx.dimensionId, pos)
    if TrackCasing.geometryOf(shape or "", TrackCasing.STANDARD, False) is None or gaugeAt(ctx.dimensionId, pos) is None:
        return None
    creative = not ctx.deployer and _gameType(ctx.playerId) == _CREATIVE
    change = useChange(getCasing(ctx.dimensionId, pos), ctx.handItemName or "", TrackCasing.canAlternate(shape))
    if change is None:
        return None
    block, flag, consume, refund = change
    setCasing(ctx.dimensionId, pos, block, flag)
    if not creative:
        if consume:
            _consume(ctx)
        if refund:
            _give(ctx, refund)
    return True


def useChange(current, held, canToggle):
    if held:
        if not TrackCasing.isCasingBlock(held):
            return None
        if current and current[0] == held:
            return held, (not current[1]) and canToggle, False, None
        return held, bool(current[1]) if current else False, True, current[0] if current else None
    if current is None:
        return None
    return None, False, False, current[0]


def _consume(ctx):
    if ctx.deployer:
        if ctx.deployerConsume:
            ctx.deployerConsume(1)
        return
    count = int((ctx.handItem or {}).get("count", 0))
    if count > 0:
        compFactory.CreateItem(ctx.playerId).SetInvItemNum(ctx.selectSlot, count - 1)


def _give(ctx, block):
    item = {"newItemName": block, "count": 1}
    if ctx.deployer:
        if ctx.deployerGive:
            ctx.deployerGive(item)
        return
    giveItemToPlayer(ctx.playerId, item, ctx.dimensionId)


def useOnCurve(playerId, key):
    dimComp = compFactory.CreateDimension(playerId)
    dimensionId = dimComp.GetEntityDimensionId() if dimComp else None
    record = getCurveByKey(dimensionId, key) if dimensionId is not None else None
    if record is None or _gameType(playerId) == _ADVENTURE:
        return
    if TrackCasing.gaugeOfType(trackTypeOf(record.get("m") or ANDESITE)) is None:
        return
    p1, p2 = record["p"][0], record["p"][1]
    mid = [(p1[i] + p2[i]) / 2.0 + 0.5 for i in range(3)]
    foot = compFactory.CreatePos(playerId).GetFootPos()
    if not foot or sum((foot[i] - mid[i]) ** 2 for i in range(3)) > _CURVE_RANGE ** 2:
        return
    itemComp = compFactory.CreateItem(playerId)
    held = itemComp.GetPlayerItem(_CARRIED, 0) or {}
    heldName = (held.get("newItemName") or "") if held.get("count", 0) > 0 else ""
    change = useChange(getCurveCasing(dimensionId, key), heldName, True)
    if change is None:
        return
    block, flag, consume, refund = change
    setCurveCasing(dimensionId, key, block, flag)
    if _gameType(playerId) == _CREATIVE:
        return
    if consume:
        itemComp.SetInvItemNum(itemComp.GetSelectSlotId(), int(held.get("count", 1)) - 1)
    if refund:
        giveItemToPlayer(playerId, {"newItemName": refund, "count": 1}, dimensionId)


def _blockName(pos, dimensionId):
    return (compFactory.CreateBlockInfo(levelId).GetBlockNew(pos, dimensionId) or {}).get("name")


def _wanted(shape, material, value):
    gauge = TrackCasing.gaugeOfType(trackTypeOf(material or ANDESITE))
    if shape is None or gauge is None:
        return (), ()
    every = TrackCasing.collisionOffsets(shape, gauge, False)
    return every, TrackCasing.collisionOffsets(shape, gauge, value[1]) if value else ()


def _placeCollision(dimensionId, pos, offsets):
    blockInfo = compFactory.CreateBlockInfo(levelId)
    for dx, dz in offsets:
        cell = (pos[0] + dx, pos[1], pos[2] + dz)
        if _blockName(cell, dimensionId) == "minecraft:air":
            blockInfo.SetBlockNew(cell, {"name": COLLISION, "aux": 0}, 0, dimensionId)


def onCasingChanged(dimensionId, pos, value, shape, material):
    every, wanted = _wanted(shape, material, value)
    removed = False
    blockInfo = compFactory.CreateBlockInfo(levelId)
    for dx, dz in every:
        if (dx, dz) in wanted:
            continue
        cell = (pos[0] + dx, pos[1], pos[2] + dz)
        if _blockName(cell, dimensionId) == COLLISION:
            blockInfo.SetBlockNew(cell, _AIR, 0, dimensionId)
            removed = True
    _placeCollision(dimensionId, pos, wanted)
    if removed:
        for dx in range(-4, 5):
            for dz in range(-4, 5):
                other = (pos[0] + dx, pos[1], pos[2] + dz)
                casing = getCasing(dimensionId, other) if (dx or dz) else None
                if casing:
                    _placeCollision(dimensionId, other, _wanted(getShapeAt(dimensionId, other),
                                                                getMaterialAt(dimensionId, other), casing)[1])


def _snowsAt(pos, dimensionId):
    biomeComp = compFactory.CreateBiome(levelId)
    name = biomeComp.GetBiomeName(pos, dimensionId)
    info = biomeComp.GetBiomeInfo(name) if name else None
    temperature = (info or {}).get("temperature")
    if temperature is None:
        return False
    return float(temperature) - max(0.0, pos[1] - 80) * 0.05 / 40.0 < _SNOW_TEMPERATURE


def snowOn(dimensionId, pos):
    if gaugeAt(dimensionId, pos) is None:
        return False
    if random.random() < 0.5:
        for key, _record in curvesAt(dimensionId, pos):
            if getCurveCasing(dimensionId, key) is None:
                return setCurveCasing(dimensionId, key, TrackCasing.SNOW, False)
    shape = getShapeAt(dimensionId, pos)
    if TrackCasing.geometryOf(shape or "", TrackCasing.STANDARD, False) is None or getCasing(dimensionId, pos) is not None:
        return False
    return setCasing(dimensionId, pos, TrackCasing.SNOW, TrackCasing.canAlternate(shape))


def snowTick():
    if not compFactory.CreateWeather(levelId).IsRaining():
        return
    blockInfo = compFactory.CreateBlockInfo(levelId)
    for playerId in serverApi.GetPlayerList():
        dimComp = compFactory.CreateDimension(playerId)
        if not dimComp or dimComp.GetEntityDimensionId() != _OVERWORLD:
            continue
        foot = compFactory.CreatePos(playerId).GetFootPos()
        if not foot:
            continue
        cx, cz = int(math.floor(foot[0])), int(math.floor(foot[2]))
        for _ in range(_SNOW_SAMPLES):
            x, z = cx + random.randint(-_SNOW_RADIUS, _SNOW_RADIUS), cz + random.randint(-_SNOW_RADIUS, _SNOW_RADIUS)
            top = blockInfo.GetTopBlockHeight((x, z), _OVERWORLD)
            if top is None:
                continue
            for pos in ((x, int(top) + 1, z), (x, int(top), z)):
                if isTrackBlock(_blockName(pos, _OVERWORLD) or ""):
                    if _snowsAt(pos, _OVERWORLD):
                        snowOn(_OVERWORLD, pos)
                    break


def onRollerVisit(dimensionId, pos):
    if not option("rollersClearSnow"):
        return
    casing = getCasing(dimensionId, pos)
    if casing and casing[0] == TrackCasing.SNOW:
        setCasing(dimensionId, pos, None)
    for key, _record in curvesAt(dimensionId, pos):
        curveCasing = getCurveCasing(dimensionId, key)
        if curveCasing and curveCasing[0] == TrackCasing.SNOW:
            setCurveCasing(dimensionId, key, None)
