# -*- coding: utf-8 -*-

import math
import random
import re

from ..ArrisKit.Server.PlayerItems import giveItemToPlayer
from ..CreateSDK.Replaceable import VANILLA_REPLACEABLE_BLOCKS
from ..CreateSDK.ServerInteractions import _registerHandler
from ..CreateSDK.TrackCasing import ANDESITE, isTrackBlock, trackTypeOf
from ..CreateSDK.TrackCasingServer import (_load, curvesAt, getCasing, getCurveByKey, getCurveCasing, getMaterialAt,
                                           getPiecesAt, getShapeAt, isFaceSturdy, onCasingChangedHooks, onTrackPlacedHooks,
                                           setCasing, setCurveCasing, setTrackVisitHook, tracksIn)
from ..CreateSDK.Wrenching import mayBuild
from ..QuModLibs.Server import AllowCall, InjectHttpPlayerId, levelId, serverApi
from ..Shared import TrackCasing
from .Configs import option
from .EventListen import listenServerEvent
from .WaterCells import clearBlock, isWaterSource, putBlock

compFactory = serverApi.GetEngineCompFactory()
COLLISION = TrackCasing.COLLISION
_CREATIVE = 1
_CARRIED = serverApi.GetMinecraftEnum().ItemPosType.CARRIED
_CURVE_KEY = re.compile(r"^-?\d{1,8},-?\d{1,4},-?\d{1,8}\|-?\d{1,8},-?\d{1,4},-?\d{1,8}$")
_CURVE_RANGE = 64.0
_LIQUIDS = frozenset(("minecraft:water", "minecraft:flowing_water", "minecraft:lava", "minecraft:flowing_lava"))
_SWEEP_SECONDS = 5
_SWEEP_CHUNKS = 3
_SNOW_INTERVAL = 10.0
_SNOW_CHANCE = _SNOW_INTERVAL * 20 / 4096.0
_SNOW_RADIUS = 48
_SNOW_TEMPERATURE = 0.15
_SNOW_LIGHT = 10
_LIGHT_STEPS = 5
_LIGHT_SEARCHES = 32
_SKY_TOP = 319
_NO_SNOW_ON = frozenset(("minecraft:ice", "minecraft:packed_ice", "minecraft:barrier"))
_SNOW_ON = frozenset(("minecraft:honey_block", "minecraft:soul_sand", "minecraft:mud"))
_OVERWORLD = 0
_OFFSETS = ((0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))
_cased = {}
_unsettled = set()
_phase = [0]


def registerTrackCasing(ctx):
    from ..CreateSDK.TrainServer import MODE_USE, rpcEndpoint

    _registerHandler(0, _isCasingUse, _onCasingUse, True)
    onCasingChangedHooks.append(onCasingChanged)
    onTrackPlacedHooks.append(onTrackPlaced)
    setTrackVisitHook(onRollerVisit)
    listenServerEvent("BlockRandomTickServerEvent", _onRandomTick)
    game = compFactory.CreateGame(levelId)
    game.AddRepeatedTimer(1.0, sweepTick)
    game.AddRepeatedTimer(_SNOW_INTERVAL, snowTick)
    if ctx.hasCapability("replaceable_blocks"):
        ctx.ext.registerReplaceableBlock(COLLISION)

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
    if not ctx.deployer and not mayBuild(serverApi, ctx.playerId):
        return None
    pos = _pos(ctx)
    if ctx.handItemName and getPiecesAt(ctx.dimensionId, pos):
        return None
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
    if record is None or not mayBuild(serverApi, playerId):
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


def _around(pos, radius):
    return [(pos[0] + dx, pos[1], pos[2] + dz) for dx, dz in TrackCasing.grid(radius)]


def collisionCells(dimensionId, pos):
    casing = getCasing(dimensionId, pos)
    shape = getShapeAt(dimensionId, pos) if casing else None
    gauge = gaugeAt(dimensionId, pos) if shape else None
    if gauge is None:
        return []
    return [(pos[0] + dx, pos[1], pos[2] + dz) for dx, dz in TrackCasing.collisionOffsets(shape, gauge, casing[1])]


def _putCollision(dimensionId, cell):
    block = compFactory.CreateBlockInfo(levelId).GetBlockNew(cell, dimensionId) or {}
    name = block.get("name")
    if name == COLLISION or name not in VANILLA_REPLACEABLE_BLOCKS or (name in _LIQUIDS and not isWaterSource(block)):
        return
    putBlock(cell, COLLISION, 0, dimensionId)


def onCasingChanged(dimensionId, pos, value, _shape, _material):
    if dimensionId in _cased:
        _note(_cased[dimensionId], pos, value is not None and not value[1])
    _queue(dimensionId, pos)


def onTrackPlaced(dimensionId, pos, _base, _rot):
    pos = (int(pos[0]), int(pos[1]), int(pos[2]))
    if getCasing(dimensionId, pos) is not None:
        _queue(dimensionId, pos)


def _queue(dimensionId, pos):
    if not _unsettled:
        compFactory.CreateGame(levelId).AddTimer(0.0, settleQueued)
    _unsettled.add((dimensionId, pos))


def settleQueued():
    queued = list(_unsettled)
    _unsettled.clear()
    area = set((dimensionId, cell) for dimensionId, pos in queued for cell in _around(pos, 2))
    tracks = set((dimensionId, other) for dimensionId, pos in queued for other in _around(pos, 4))
    wanted = set((dimensionId, cell) for dimensionId, other in tracks for cell in collisionCells(dimensionId, other))
    for dimensionId, cell in area:
        if (dimensionId, cell) in wanted:
            _putCollision(dimensionId, cell)
        elif _blockName(cell, dimensionId) == COLLISION:
            clearBlock(cell, dimensionId)


def _note(index, pos, cased):
    chunk = (pos[0] >> 4, pos[2] >> 4)
    if cased:
        index.setdefault(chunk, set()).add(pos)
    elif chunk in index:
        index[chunk].discard(pos)
        if not index[chunk]:
            del index[chunk]


def _casedIn(dimensionId):
    index = _cased.get(dimensionId)
    if index is None:
        index = _cased[dimensionId] = {}
        for key, value in ((_load().get(str(dimensionId)) or {}).get("casings") or {}).items():
            if not value[1]:
                _note(index, _parse(key), True)
    return index


def _parse(key):
    x, y, z = key.split(",")
    return int(x), int(y), int(z)


def _players():
    out = []
    for playerId in serverApi.GetPlayerList():
        dimComp = compFactory.CreateDimension(playerId)
        dimensionId = dimComp.GetEntityDimensionId() if dimComp else None
        foot = compFactory.CreatePos(playerId).GetFootPos()
        if dimensionId is not None and foot:
            out.append((dimensionId, foot))
    return out


def sweepTick():
    _phase[0] = (_phase[0] + 1) % _SWEEP_SECONDS
    chunks = set()
    for dimensionId, foot in _players():
        cx, cz = int(math.floor(foot[0])) >> 4, int(math.floor(foot[2])) >> 4
        chunks.update((dimensionId, cx + dx, cz + dz) for dx, dz in TrackCasing.grid(_SWEEP_CHUNKS))
    for dimensionId, cx, cz in chunks:
        for pos in tuple(_casedIn(dimensionId).get((cx, cz), ())):
            if sum(pos) % _SWEEP_SECONDS == _phase[0]:
                for cell in collisionCells(dimensionId, pos):
                    _putCollision(dimensionId, cell)


def _onRandomTick(args):
    if args.get("fullName") != COLLISION:
        return
    cell = (int(args["posX"]), int(args["posY"]), int(args["posZ"]))
    dimensionId = args.get("dimensionId", 0)
    if not any(cell in collisionCells(dimensionId, other) for other in _around(cell, 2)):
        clearBlock(cell, dimensionId)


def _coldAt(pos, dimensionId):
    biomeComp = compFactory.CreateBiome(levelId)
    name = biomeComp.GetBiomeName(pos, dimensionId)
    info = biomeComp.GetBiomeInfo(name) if name else None
    temperature = (info or {}).get("temperature")
    if temperature is None:
        return False
    return float(temperature) - max(0.0, pos[1] - 80) * 0.05 / 40.0 < _SNOW_TEMPERATURE


def _snowSticks(pos, dimensionId):
    below = (pos[0], pos[1] - 1, pos[2])
    name = _blockName(below, dimensionId)
    if not name or name in _NO_SNOW_ON:
        return False
    return name in _SNOW_ON or isFaceSturdy(below, dimensionId, "up", name)


def _blockLit(blockInfo, pos, searches):
    def level(cell):
        return blockInfo.GetBlockLightLevel(cell, _OVERWORLD) or 0

    here = level(pos)
    if here < _SNOW_LIGHT:
        return False
    sky = level((pos[0], _SKY_TOP, pos[2]))
    if here > sky or sky >= 14 or searches[0] <= 0:
        return True
    searches[0] -= 1
    seen, front = set((pos,)), [pos]
    for step in range(1, _LIGHT_STEPS + 1):
        around = set((x + dx, y + dy, z + dz) for x, y, z in front for dx, dy, dz in _OFFSETS) - seen
        seen |= around
        levels = dict((cell, level(cell)) for cell in around)
        if any(value > sky and value - step >= _SNOW_LIGHT for value in levels.values()):
            return True
        front = [cell for cell, value in levels.items() if value]
    return False


def _snowable(dimensionId, pos):
    if getPiecesAt(dimensionId, pos):
        return None, False
    curves = [key for key, _record in curvesAt(dimensionId, pos) if getCurveCasing(dimensionId, key) is None]
    shape = getShapeAt(dimensionId, pos)
    straight = TrackCasing.geometryOf(shape or "", TrackCasing.STANDARD, False) is not None and getCasing(dimensionId, pos) is None
    return (curves[0] if curves else None), straight


def snowOn(dimensionId, pos):
    curve, straight = _snowable(dimensionId, pos)
    snowed = False
    if curve is not None and random.random() < 0.5:
        snowed = setCurveCasing(dimensionId, curve, TrackCasing.SNOW, False)
    if straight:
        snowed = setCasing(dimensionId, pos, TrackCasing.SNOW, TrackCasing.canAlternate(getShapeAt(dimensionId, pos))) or snowed
    return snowed


def _pickedTracks(tracks):
    count = len(tracks) * _SNOW_CHANCE
    count = int(count) + (1 if random.random() < count - int(count) else 0)
    return [_parse(key) for key in random.sample(list(tracks), min(count, len(tracks)))] if count else []


def snowTick():
    if not compFactory.CreateWeather(levelId).IsRaining():
        return
    near = [foot for dimensionId, foot in _players() if dimensionId == _OVERWORLD]
    if not near:
        return
    blockInfo = compFactory.CreateBlockInfo(levelId)
    searches = [_LIGHT_SEARCHES]
    for pos in _pickedTracks(tracksIn(_OVERWORLD)[0]):
        if not any(abs(pos[0] - foot[0]) <= _SNOW_RADIUS and abs(pos[2] - foot[2]) <= _SNOW_RADIUS for foot in near):
            continue
        top = blockInfo.GetTopBlockHeight((pos[0], pos[2]), _OVERWORLD)
        if top is None or int(top) not in (pos[1] - 1, pos[1]) or not any(_snowable(_OVERWORLD, pos)):
            continue
        if _coldAt(pos, _OVERWORLD) and _snowSticks(pos, _OVERWORLD) and not _blockLit(blockInfo, pos, searches):
            snowOn(_OVERWORLD, pos)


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
