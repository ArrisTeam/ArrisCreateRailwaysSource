# -*- coding: utf-8 -*-

from ..CreateSDK.TrackMaterialFamily import isTrackBlock
from ..QuModLibs.Server import levelId, serverApi
from .Configs import option
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()

CREEPER = "minecraft:creeper"
GHAST_FIREBALL = "minecraft:fireball"
GHAST = "minecraft:ghast"
SOURCE_TYPES = frozenset((CREEPER, GHAST_FIREBALL, GHAST))
NEARBY_TYPES = frozenset((CREEPER, GHAST_FIREBALL))
SEARCH_RADIUS = 2


def _typeOf(entityId):
    typeComp = compFactory.CreateEngineType(entityId)
    return typeComp.GetEngineTypeStr() if typeComp else None


def _nearbyBlast(explodePos, dimensionId):
    if not explodePos or len(explodePos) < 3:
        return False
    cell = [int(explodePos[i] // 1) for i in range(3)]
    start = tuple(c - SEARCH_RADIUS for c in cell)
    end = tuple(c + SEARCH_RADIUS + 1 for c in cell)
    entities = compFactory.CreateGame(levelId).GetEntitiesInSquareArea(None, start, end, dimensionId) or []
    return any(_typeOf(entityId) in NEARBY_TYPES for entityId in entities)


def isProtectedBlast(sourceId, explodePos, dimensionId):
    if sourceId:
        sourceType = _typeOf(sourceId)
        if sourceType:
            return sourceType in SOURCE_TYPES
    return _nearbyBlast(explodePos, dimensionId)


def _onExplosion(args):
    blocks = args.get("blocks") or []
    dimensionId = args.get("dimensionId", 0)
    if not blocks or option("creeperTrackDamage") \
            or not isProtectedBlast(args.get("sourceId"), args.get("explodePos"), dimensionId):
        return
    blockInfo = compFactory.CreateBlockInfo(levelId)
    for index, entry in enumerate(blocks):
        if len(entry) < 4 or entry[3]:
            continue
        pos = (int(entry[0]), int(entry[1]), int(entry[2]))
        if isTrackBlock((blockInfo.GetBlockNew(pos, dimensionId) or {}).get("name")):
            blocks[index] = [entry[0], entry[1], entry[2], True]


def registerTrackExplosions(ctx):
    listenServerEvent("ExplosionServerEvent", _onExplosion)
