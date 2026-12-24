# -*- coding: utf-8 -*-

from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.Wrenching import mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Trapdoors
from .HandSwing import NO_SWING

compFactory = serverApi.GetEngineCompFactory()
WRENCH_PRIORITY = 60


def registerTrapdoors(ctx):
    Trapdoors.registerTrapdoors(ctx)
    _registerHandler(WRENCH_PRIORITY, _isWrenchOnTrapdoor, _wrench)


def _isWrenchOnTrapdoor(ctx):
    return ctx.handItemName == Trapdoors.WRENCH and Trapdoors.isTrapdoor(ctx.blockName) and not ctx.sneaking


def _wrench(ctx):
    if not mayBuild(serverApi, ctx.playerId):
        return None
    if not checkCooldown(ctx.playerId, ctx.blockPos):
        return NO_SWING
    blockState = compFactory.CreateBlockState(levelId)
    states = blockState.GetBlockStates(tuple(ctx.blockPos), ctx.dimensionId) or {}
    aux = blockState.GetBlockAuxValueFromStates(ctx.blockName, Trapdoors.wrenched(states)) if states else None
    if aux is None or aux < 0:
        return NO_SWING
    compFactory.CreateBlockInfo(levelId).SetBlockNew(tuple(ctx.blockPos), {"name": ctx.blockName, "aux": aux}, 0,
                                                     ctx.dimensionId, True, False)
    return True
