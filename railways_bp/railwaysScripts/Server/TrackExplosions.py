# -*- coding: utf-8 -*-

import random

from ..CreateSDK.TrackExplosions import getPiecesAt, isTrackBlock, itemOf, ofBlock
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import TrackBuffers, TrackExplosions
from .Configs import option
from .EventListen import listenServerEvent
from .WaterCells import clearBlock

compFactory = serverApi.GetEngineCompFactory()
SEARCH_RADIUS = 2
CHARGE_EVENT = "minecraft:become_charged"
CHARGED_KEY = "railways:charged"


def registerTrackExplosions(ctx):
    listenServerEvent("ExplosionServerEvent", _onExplosion)
    listenServerEvent("EntityDefinitionsEventServerEvent", _onEntityEvent)


def _onEntityEvent(args):
    if args.get("eventName") == CHARGE_EVENT and args.get("entityId"):
        compFactory.CreateExtraData(args["entityId"]).SetExtraData(CHARGED_KEY, True)


def _typeOf(entityId):
    typeComp = compFactory.CreateEngineType(entityId)
    name = typeComp.GetEngineTypeStr() if typeComp else None
    if name == TrackExplosions.CREEPER and compFactory.CreateExtraData(entityId).GetExtraData(CHARGED_KEY):
        return TrackExplosions.CHARGED_CREEPER
    return name


def blastSource(sourceId, explodePos, dimensionId):
    name = _typeOf(sourceId) if sourceId else None
    if name in TrackExplosions.SELF_BLASTING or not explodePos or len(explodePos) < 3:
        return name
    wanted = TrackExplosions.OWNED if name else TrackExplosions.NEARBY
    cell = [int(explodePos[i] // 1) for i in range(3)]
    start = tuple(c - SEARCH_RADIUS for c in cell)
    end = tuple(c + SEARCH_RADIUS + 1 for c in cell)
    found = []
    for entityId in compFactory.CreateGame(levelId).GetEntitiesInSquareArea(None, start, end, dimensionId) or ():
        near = _typeOf(entityId)
        foot = compFactory.CreatePos(entityId).GetFootPos() if near in wanted else None
        if foot:
            found.append((near, foot))
    return TrackExplosions.nearest(explodePos, found) or name


def _nameAt(blockInfo, pos, dimensionId):
    return (blockInfo.GetBlockNew(pos, dimensionId) or {}).get("name")


def _cancel(blocks, index):
    blocks[index] = list(blocks[index][:3]) + [True]


def _onExplosion(args):
    blocks = args.get("blocks") or []
    if not blocks:
        return
    dimensionId = args.get("dimensionId", 0)
    source = blastSource(args.get("sourceId"), args.get("explodePos"), dimensionId)
    spared = source in TrackExplosions.SPARES_TRACKS and not option("creeperTrackDamage")
    chance = TrackExplosions.keepChance(source)
    if not spared and chance is None:
        return
    blockInfo = compFactory.CreateBlockInfo(levelId)
    taken, witnesses = [], []
    for index, entry in enumerate(blocks):
        if len(entry) < 4 or entry[3]:
            continue
        pos = (int(entry[0]), int(entry[1]), int(entry[2]))
        name = _nameAt(blockInfo, pos, dimensionId)
        if isTrackBlock(name) and spared:
            _cancel(blocks, index)
        elif TrackExplosions.isWitness(name):
            witnesses.append((index, pos, name))
        elif chance is not None and (name in TrackBuffers.BLOCKS or isTrackBlock(name) and not getPiecesAt(dimensionId, pos)):
            taken.append((index, pos, name))
    if not witnesses:
        witnesses, taken = taken[:1], taken[1:]
    for index, _pos, _name in taken:
        _cancel(blocks, index)
    if taken:
        compFactory.CreateGame(levelId).AddTimer(0.0, _settle, taken, witnesses, chance, dimensionId)


def _settle(taken, witnesses, chance, dimensionId):
    blockInfo = compFactory.CreateBlockInfo(levelId)
    if all(_nameAt(blockInfo, pos, dimensionId) == name for _index, pos, name in witnesses):
        return
    rules = compFactory.CreateGame(levelId).GetGameRulesInfoServer() or {}
    drops = (rules.get("option_info") or {}).get("tile_drops", True)
    itemComp = compFactory.CreateItem(levelId) if drops else None
    for _index, pos, name in taken:
        if _nameAt(blockInfo, pos, dimensionId) != name:
            continue
        clearBlock(pos, dimensionId)
        if itemComp is not None and random.random() < chance:
            item = TrackBuffers.STANDARD if name in TrackBuffers.BLOCKS else itemOf(ofBlock(name))
            itemComp.SpawnItemToLevel({"newItemName": item, "newAuxValue": 0, "count": 1}, dimensionId,
                                      tuple(v + 0.5 for v in pos))
