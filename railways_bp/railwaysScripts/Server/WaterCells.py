# -*- coding: utf-8 -*-

from ..QuModLibs.Server import levelId, serverApi

compFactory = serverApi.GetEngineCompFactory()
WATER = "minecraft:water"
FLOWING_WATER = "minecraft:flowing_water"
AIR = "minecraft:air"


def isWaterSource(block):
    return bool(block) and block.get("name") in (WATER, FLOWING_WATER) and not int(block.get("aux", 0) or 0)


def putBlock(pos, name, aux, dimensionId):
    blockInfo = compFactory.CreateBlockInfo(levelId)
    water = isWaterSource(blockInfo.GetBlockNew(pos, dimensionId))
    if not blockInfo.SetBlockNew(pos, {"name": name, "aux": aux}, 0, dimensionId):
        return False
    if water and not blockInfo.GetLiquidBlock(pos, dimensionId):
        blockInfo.SetLiquidBlock(pos, {"name": WATER, "aux": 0}, dimensionId)
    return True


def clearBlock(pos, dimensionId):
    blockInfo = compFactory.CreateBlockInfo(levelId)
    name = FLOWING_WATER if isWaterSource(blockInfo.GetLiquidBlock(pos, dimensionId)) else AIR
    blockInfo.SetBlockNew(pos, {"name": name, "aux": 0}, 0, dimensionId)
