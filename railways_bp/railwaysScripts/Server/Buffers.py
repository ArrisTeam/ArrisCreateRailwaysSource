# -*- coding: utf-8 -*-

from ..CreateSDK.BlockFx import playBlockDestroyEffect
from ..CreateSDK.Copycats import addShape
from ..CreateSDK.CopycatServer import getCopycatManager, setShapeSneakWrench, statesChanged
from ..CreateSDK.Placements import PlacementRules
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.Wrenching import _playWrenchRotateSound, mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Buffers, DeployerPlayer
from .HandSwing import NO_SWING

compFactory = serverApi.GetEngineCompFactory()
_ADVENTURE = 2
WRENCH_PRIORITY = 60


class RailwaysBufferPlacement(PlacementRules):

    BLOCK_ID = ""

    def onPlace(self, args):
        blockState = compFactory.CreateBlockState(levelId)
        states = dict(blockState.GetBlockStatesFromAuxValue(self.BLOCK_ID, int(args.get("auxData", 0) or 0)) or {})
        states.update(Buffers.placedStates(self.BLOCK_ID, int(args.get("face", 1)), states.get(Buffers.STATE_FACING),
                                           float(args.get("clickY", 0.5) or 0.0)))
        aux = blockState.GetBlockAuxValueFromStates(self.BLOCK_ID, states)
        if aux is not None and aux >= 0:
            args["auxData"] = aux


def registerBuffers(ctx):
    for base in Buffers.COPYCAT_HEADSTOCKS:
        addShape(base, **Buffers.shapeOptions(ctx))
        setShapeSneakWrench(base, _copycatSneakWrench)
    for name in sorted(Buffers.PLACED):
        type("RailwaysBufferPlacement_" + name.split(":", 1)[1], (RailwaysBufferPlacement,), {"BLOCK_ID": name})
    _registerHandler(0, _isBufferUse, _onUse, True)
    _registerHandler(WRENCH_PRIORITY, _isWrench, _wrench)
    if ctx.hasCapability("deployer_placed_block"):
        for name in sorted(Buffers.PLACED):
            ctx.ext.deployers.registerPlacedBlock(name, _deployerPlaced)


def _copycatSneakWrench(playerId, blockPos, dimensionId, _blockName, _args):
    manager = getCopycatManager()
    if manager.readCell(dimensionId, blockPos)[0] is None:
        return False
    manager._onWrench(playerId, blockPos, dimensionId, False)
    return True


def _deployerPlaced(ctx):
    states = Buffers.placedStates(ctx.blockName, ctx.face, DeployerPlayer.facingOf(ctx.face), DeployerPlayer.CLICK)
    compFactory.CreateBlockState(levelId).SetBlockStates(tuple(ctx.pos), states, ctx.dimensionId)
    if ctx.blockName in Buffers.COPYCAT_HEADSTOCKS:
        statesChanged(ctx.dimensionId, tuple(ctx.pos))


def _isBufferUse(ctx):
    return not ctx.sneaking and Buffers.claimsUse(ctx.blockName, ctx.handItemName or "")


def _onUse(ctx):
    if not ctx.deployer and compFactory.CreateGame(levelId).GetPlayerGameType(ctx.playerId) == _ADVENTURE:
        return None
    pos, dimensionId = tuple(int(v) for v in ctx.blockPos), ctx.dimensionId
    blockState = compFactory.CreateBlockState(levelId)
    change = Buffers.useChange(ctx.blockName, ctx.handItemName or "", blockState.GetBlockStates(pos, dimensionId) or {})
    if change is None or not blockState.SetBlockStates(pos, change, dimensionId):
        return None
    playBlockDestroyEffect(pos, Buffers.effectBlockOf(ctx.blockName, change), 0, dimensionId)
    return True


def _isWrench(ctx):
    return ctx.handItemName == Buffers.WRENCH and not ctx.sneaking and ctx.blockName in Buffers.ALL


def _wrench(ctx):
    if not mayBuild(serverApi, ctx.playerId):
        return None
    if not checkCooldown(ctx.playerId, ctx.blockPos):
        return NO_SWING
    pos, dimensionId = tuple(int(v) for v in ctx.blockPos), ctx.dimensionId
    blockState = compFactory.CreateBlockState(levelId)
    change = Buffers.wrenchChange(ctx.blockName, blockState.GetBlockStates(pos, dimensionId) or {}, int(ctx.clickedFace))
    if change is None:
        return True
    name, states = change
    aux = blockState.GetBlockAuxValueFromStates(name, states)
    if aux is None or aux < 0:
        return True
    compFactory.CreateBlockInfo(levelId).SetBlockNew(pos, {"name": name, "aux": aux}, 0, dimensionId, True, False)
    _playWrenchRotateSound(pos, dimensionId=dimensionId)
    return True
