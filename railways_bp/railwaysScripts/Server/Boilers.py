# -*- coding: utf-8 -*-

from ..CreateSDK.PlacementHelpers import IPlacementHelper, PlacementOffset, assistRange, getRegistry, holdsSingle
from ..CreateSDK.Placements import PlacementRules, isShifting
from ..CreateSDK.Replaceable import isReplaceableName
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.Wrenching import _playWrenchRotateSound, mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Boilers
from .HandSwing import NO_SWING
from .Palettes import orientPlaced

compFactory = serverApi.GetEngineCompFactory()
WRENCH_PRIORITY = 60


def registerBoilers(ctx):
    for name in sorted(Boilers.BLOCKS):
        type("RailwaysBoilerPlacement_" + name.split(":", 1)[1], (RailwaysBoilerPlacement,), {"BLOCK_ID": name})
    registry = getRegistry()
    sample = sorted(Boilers.BLOCKS)[0]
    if not any(type(existing).__name__ == RailwaysBoilerHelper.__name__
               for existing in registry.findMatchingHelpers(sample, sample)):
        registry.register(RailwaysBoilerHelper())
    _registerHandler(WRENCH_PRIORITY, _isWrenchOnBoiler, _wrench)
    _registerHandler(0, _isBoilerOnBoiler, _placeAlong)
    transforms, deployed = ctx.hasCapability("block_state_transforms"), ctx.hasCapability("deployer_placed_block")
    for name in sorted(Boilers.BLOCKS):
        if transforms:
            ctx.ext.schematic.registerStateTransform(name, _transformed)
        if deployed:
            ctx.ext.deployers.registerPlacedBlock(name, _onDeployed)


def _transformed(states, transform):
    return Boilers.transformed(states, transform.axis, transform.turns)


def _onDeployed(ctx):
    orientPlaced(ctx, Boilers.deployedStates(ctx.face))


def _states(pos, dimensionId):
    return compFactory.CreateBlockState(levelId).GetBlockStates(tuple(pos), dimensionId) or {}


def _aux(blockName, states):
    aux = compFactory.CreateBlockState(levelId).GetBlockAuxValueFromStates(blockName, states)
    return aux if aux is not None and aux >= 0 else None


def _yaw(playerId):
    rot = compFactory.CreateRot(playerId).GetRot() if playerId else None
    return float(rot[1]) if rot else 0.0


class RailwaysBoilerPlacement(PlacementRules):

    BLOCK_ID = ""

    def onPlace(self, args):
        playerId = args.get("entityId")
        states = Boilers.placedStates(int(args.get("face", 1)), _yaw(playerId), bool(playerId and isShifting(playerId)))
        aux = _aux(self.BLOCK_ID, states) if states else None
        if aux is not None:
            args["auxData"] = aux


def _blockAt(pos, dimensionId):
    return compFactory.CreateBlockInfo(levelId).GetBlockNew(tuple(pos), dimensionId) or {}


class RailwaysBoilerHelper(IPlacementHelper):

    def getItemPredicate(self):
        return sorted(Boilers.BLOCKS)

    def getStatePredicate(self):
        return sorted(Boilers.BLOCKS)

    def getOffset(self, playerId, pos, blockName, blockAuxValue, face, clickPos, itemDict, dimensionId):
        itemName = (itemDict or {}).get("newItemName") or (itemDict or {}).get("itemName") or ""
        states = _states(pos, dimensionId)
        axis = states.get(Boilers.STATE_AXIS)
        if not Boilers.isBoiler(itemName) or axis not in Boilers.AXES:
            return PlacementOffset.fail()

        def alongAt(at):
            block = _blockAt(at, dimensionId)
            return Boilers.isBoiler(block.get("name", "")) and _states(at, dimensionId).get(Boilers.STATE_AXIS) == axis

        def replaceableAt(at):
            return isReplaceableName(_blockAt(at, dimensionId).get("name", ""))

        target = Boilers.helperTarget(tuple(int(v) for v in pos), axis, clickPos or (0.5, 0.5, 0.5),
                                      assistRange(holdsSingle(playerId)), alongAt, replaceableAt)
        if target is None:
            return PlacementOffset.fail()
        return PlacementOffset.success(target, itemName, states=Boilers.helperStates(states))


def _isBoilerOnBoiler(ctx):
    return not ctx.sneaking and Boilers.isBoiler(ctx.handItemName) and Boilers.isBoiler(ctx.blockName)


def _placeAlong(ctx):
    x, y, z = (int(value) for value in ctx.blockPos)
    return getRegistry().handleItemUseOn({
        "entityId": ctx.playerId, "itemDict": ctx.handItem, "x": x, "y": y, "z": z, "dimensionId": ctx.dimensionId,
        "blockName": ctx.blockName, "blockAuxValue": 0, "face": ctx.clickedFace, "clickX": ctx.clickX, "clickY": ctx.clickY,
        "clickZ": ctx.clickZ})


def _isWrenchOnBoiler(ctx):
    return ctx.handItemName == Boilers.WRENCH and Boilers.isBoiler(ctx.blockName) and not ctx.sneaking


def _wrench(ctx):
    if not mayBuild(serverApi, ctx.playerId):
        return None
    if not checkCooldown(ctx.playerId, ctx.blockPos):
        return NO_SWING
    turned = Boilers.wrenched(_states(ctx.blockPos, ctx.dimensionId), int(ctx.clickedFace))
    aux = _aux(ctx.blockName, turned) if turned else None
    if aux is None:
        return True
    compFactory.CreateBlockInfo(levelId).SetBlockNew(tuple(ctx.blockPos), {"name": ctx.blockName, "aux": aux}, 0,
                                                     ctx.dimensionId, True, False)
    _playWrenchRotateSound(ctx.blockPos, dimensionId=ctx.dimensionId)
    return True
