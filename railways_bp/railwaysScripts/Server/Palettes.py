# -*- coding: utf-8 -*-

from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.Wrenching import _playWrenchRotateSound, mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Palettes
from .HandSwing import NO_SWING

compFactory = serverApi.GetEngineCompFactory()
WRENCH_PRIORITY = 60


def registerPalettes(ctx):
    _registerHandler(WRENCH_PRIORITY, _isWrenchOnStripes, _wrenchStripes)
    if ctx.hasCapability("deployer_placed_block"):
        for name in sorted(Palettes.ORIENTED_BLOCKS):
            ctx.ext.deployers.registerPlacedBlock(name, _onDeployed)


def _writeStates(pos, dimensionId, blockName, patch):
    blockState = compFactory.CreateBlockState(levelId)
    states = blockState.GetBlockStates(tuple(pos), dimensionId) or {}
    wanted = dict(states, **patch)
    if wanted == states:
        return False
    aux = blockState.GetBlockAuxValueFromStates(blockName, wanted)
    if aux is None or aux < 0:
        return False
    compFactory.CreateBlockInfo(levelId).SetBlockNew(tuple(pos), {"name": blockName, "aux": aux}, 0, dimensionId, True, False)
    return True


def orientPlaced(ctx, states):
    _writeStates(ctx.pos, ctx.dimensionId, ctx.blockName, states)


def _onDeployed(ctx):
    orientPlaced(ctx, Palettes.deployedStates(ctx.blockName, ctx.face))


def _isWrenchOnStripes(ctx):
    return ctx.handItemName == Palettes.WRENCH and not ctx.sneaking and ctx.blockName in Palettes.HAZARD_STRIPES


def _wrenchStripes(ctx):
    if not mayBuild(serverApi, ctx.playerId):
        return None
    if not checkCooldown(ctx.playerId, ctx.blockPos):
        return NO_SWING
    states = compFactory.CreateBlockState(levelId).GetBlockStates(tuple(ctx.blockPos), ctx.dimensionId) or {}
    turned = Palettes.wrenchedStripes(states, int(ctx.clickedFace))
    if turned and _writeStates(ctx.blockPos, ctx.dimensionId, ctx.blockName, turned):
        _playWrenchRotateSound(ctx.blockPos, dimensionId=ctx.dimensionId)
    return True
