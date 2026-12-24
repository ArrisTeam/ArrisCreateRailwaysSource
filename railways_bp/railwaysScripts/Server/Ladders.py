# -*- coding: utf-8 -*-

from ..CreateSDK.LadderSupport import survives, turnLadder
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.Wrenching import _playWrenchRotateSound, mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Ladders, Palettes
from .HandSwing import NO_SWING

compFactory = serverApi.GetEngineCompFactory()
WRENCH_PRIORITY = 60


def registerLadderWrench(ctx):
    if not turnLadder:
        _registerHandler(WRENCH_PRIORITY, _isWrench, _wrench)


def _isWrench(ctx):
    return ctx.handItemName == Palettes.WRENCH and not ctx.sneaking and ctx.blockName in Ladders.BLOCKS


def _wrench(ctx):
    if not mayBuild(serverApi, ctx.playerId):
        return None
    pos, dimensionId = tuple(int(v) for v in ctx.blockPos), ctx.dimensionId
    states = compFactory.CreateBlockState(levelId).GetBlockStates(pos, dimensionId) or {}
    turned = Palettes.wrenchedStripes(states, int(ctx.clickedFace))
    if turned and not survives(ctx.blockName, pos, dimensionId, turned[Palettes.STATE_CARDINAL]):
        return None
    if not checkCooldown(ctx.playerId, ctx.blockPos):
        return NO_SWING
    if turned and rewriteBlock(pos, dimensionId, ctx.blockName, dict(states, **turned)):
        _playWrenchRotateSound(pos, dimensionId=dimensionId)
    return True


def rewriteBlock(pos, dimensionId, blockName, states):
    aux = compFactory.CreateBlockState(levelId).GetBlockAuxValueFromStates(blockName, states)
    if aux is None or aux < 0:
        return False
    blockInfo = compFactory.CreateBlockInfo(levelId)
    liquid = blockInfo.GetLiquidBlock(pos, dimensionId)
    if not blockInfo.SetBlockNew(pos, {"name": blockName, "aux": aux}, 0, dimensionId):
        return False
    if liquid and not blockInfo.GetLiquidBlock(pos, dimensionId):
        blockInfo.SetLiquidBlock(pos, liquid, dimensionId)
    return True
