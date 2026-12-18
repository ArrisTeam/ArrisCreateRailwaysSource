# -*- coding: utf-8 -*-

from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.SlidingDoorWorld import wrenchTargetPos, writeStates
from ..CreateSDK.Wrenching import mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Doors

compFactory = serverApi.GetEngineCompFactory()
WRENCH_PRIORITY = 60
PANEL_BLOCK = "create:sliding_door_panel"


def registerDoors(ctx):
    Doors.registerDoors(ctx)
    _registerHandler(WRENCH_PRIORITY, _isWrenchOnDoor, _wrench)


def _isWrenchOnDoor(ctx):
    return (ctx.handItemName == Doors.WRENCH and not ctx.sneaking
            and (Doors.isDoor(ctx.blockName) or ctx.blockName == PANEL_BLOCK))


def _wrench(ctx):
    lowerPos = wrenchTargetPos(tuple(ctx.blockPos), ctx.dimensionId)
    if lowerPos is None:
        return None
    lower = compFactory.CreateBlockInfo(levelId).GetBlockNew(lowerPos, ctx.dimensionId) or {}
    if lower.get("name") not in Doors.LOWER_BLOCKS or not mayBuild(serverApi, ctx.playerId):
        return None
    if not checkCooldown(ctx.playerId, lowerPos):
        return True
    states = compFactory.CreateBlockState(levelId).GetBlockStates(lowerPos, ctx.dimensionId) or {}
    writeStates(lowerPos, ctx.dimensionId, {Doors.STATE_WINDOWED: not states.get(Doors.STATE_WINDOWED)})
    return True
