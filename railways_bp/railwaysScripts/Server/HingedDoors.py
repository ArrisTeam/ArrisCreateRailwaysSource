# -*- coding: utf-8 -*-

import random

from ..ArrisKit.Server.PlayerItems import giveItemToPlayer
from ..ArrisKit.Server.WorldFx import playWorldSound
from ..CreateSDK.BlockFx import playBlockDestroyEffect
from ..CreateSDK.CollisionShapes import FULL, classify
from ..CreateSDK.HingedDoorFamily import addHingedDoor
from ..CreateSDK.Placements import PlacementRules
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.SlidingDoors import doorLocalClick, facingFromCardinal, hingeForPlacement, placementSides
from ..CreateSDK.Wrenching import _playWrenchRemoveSound, mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import HingedDoors
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()
AIR = {"name": "minecraft:air", "aux": 0}
_CREATIVE = 1
USE_COOLDOWN = 0.25
WRENCH_PRIORITY = 60
_OFFSETS = ((0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))
_cascade = set()
_breakers = {}
_redstone = [None]


class RailwaysHingedDoorPlacement(PlacementRules):

    BLOCK_ID = ""

    def onPlace(self, args):
        pos = (int(args["x"]), int(args["y"]), int(args["z"]))
        dimensionId = args["dimensionId"]
        if _name(_above(pos), dimensionId) != "minecraft:air" or _name(_below(pos), dimensionId) == "minecraft:air":
            args["cancel"] = True
            return
        blockState = compFactory.CreateBlockState(levelId)
        states = dict(blockState.GetBlockStatesFromAuxValue(self.BLOCK_ID, int(args.get("auxData", 0) or 0)) or {})
        facing = facingFromCardinal(states.get(HingedDoors.STATE_FACING))
        if facing is None:
            return
        states[HingedDoors.STATE_HINGE] = _hinge(self.BLOCK_ID, pos, dimensionId, facing, args)
        powered = _hasSignal(pos, dimensionId) or _hasSignal(_above(pos), dimensionId)
        states.update({HingedDoors.STATE_UPPER: False, HingedDoors.STATE_OPEN: powered,
                       HingedDoors.STATE_POWERED: powered, HingedDoors.STATE_WINDOWED: False})
        aux = blockState.GetBlockAuxValueFromStates(self.BLOCK_ID, states)
        if aux is not None and aux >= 0:
            args["auxData"] = aux


def registerHingedDoorFamily(ctx):
    for name in sorted(HingedDoors.BLOCKS):
        addHingedDoor(name, HingedDoors.STATE_OPEN, HingedDoors.STATE_UPPER, HingedDoors.STATE_HINGE, HingedDoors.STATE_FACING)


def registerHingedDoors(ctx):
    for name in sorted(HingedDoors.BLOCKS):
        type("RailwaysHingedDoorPlacement_" + name.split(":", 1)[1], (RailwaysHingedDoorPlacement,), {"BLOCK_ID": name})
    if ctx.hasCapability("redstone_signals"):
        _redstone[0] = ctx.ext.redstone
        for name in sorted(HingedDoors.BLOCKS):
            ctx.ext.redstone.registerConsumerBlock(name)
    _registerHandler(WRENCH_PRIORITY, _isWrench, _wrench)
    _registerHandler(0, _isUse, _use, True)
    listenServerEvent("EntityPlaceBlockAfterServerEvent", _onPlaced)
    listenServerEvent("BlockNeighborChangedServerEvent", _onNeighborChanged)
    listenServerEvent("BlockStrengthChangedServerEvent", _onStrengthChanged)
    listenServerEvent("ServerPlayerTryDestroyBlockEvent", _onTryDestroy)
    listenServerEvent("BlockRemoveServerEvent", _onRemoved)


def _above(pos):
    return (pos[0], pos[1] + 1, pos[2])


def _below(pos):
    return (pos[0], pos[1] - 1, pos[2])


def _block(pos, dimensionId):
    return compFactory.CreateBlockInfo(levelId).GetBlockNew(tuple(pos), dimensionId) or {}


def _name(pos, dimensionId):
    return _block(pos, dimensionId).get("name") or "minecraft:air"


def _states(pos, dimensionId):
    return compFactory.CreateBlockState(levelId).GetBlockStates(tuple(pos), dimensionId) or {}


def _half(pos, dimensionId, name, upper):
    return _name(pos, dimensionId) == name and HingedDoors.isUpper(_states(pos, dimensionId)) == upper


def _door(pos, dimensionId):
    name = _name(pos, dimensionId)
    if name not in HingedDoors.BLOCKS:
        return None, None, None
    lower = HingedDoors.lowerPos(pos, _states(pos, dimensionId))
    if not _half(lower, dimensionId, name, False) or not _half(_above(lower), dimensionId, name, True):
        return None, None, None
    return lower, name, _states(lower, dimensionId)


def _writeBoth(lower, dimensionId, patch):
    blockState = compFactory.CreateBlockState(levelId)
    blockState.SetBlockStates(lower, patch, dimensionId)
    blockState.SetBlockStates(_above(lower), patch, dimensionId)


def _playDoorSound(lower, dimensionId, opened):
    sound = HingedDoors.SOUND_OPEN if opened else HingedDoors.SOUND_CLOSE
    playWorldSound(sound, (lower[0] + 0.5, lower[1] + 0.5, lower[2] + 0.5), dimensionId, 1.0, 0.9 + random.random() * 0.1)


def _isFull(pos, dimensionId):
    blockInfo = compFactory.CreateBlockInfo(levelId)
    kind = classify(blockInfo.GetBlockCollision(tuple(pos), dimensionId), tuple(pos))[0]
    return kind == FULL


def _hinge(name, pos, dimensionId, facing, args):
    leftOff, rightOff = placementSides(facing)
    left = (pos[0] + leftOff[0], pos[1], pos[2] + leftOff[2])
    right = (pos[0] + rightOff[0], pos[1], pos[2] + rightOff[2])
    localX, _localY, localZ = doorLocalClick(int(args.get("face", 1)), args.get("clickX", 0.5), args.get("clickY", 0.5),
                                             args.get("clickZ", 0.5))
    return hingeForPlacement(facing, localX, localZ, _isFull(left, dimensionId), _isFull(_above(left), dimensionId),
                             _isFull(right, dimensionId), _isFull(_above(right), dimensionId),
                             _half(left, dimensionId, name, False), _half(right, dimensionId, name, False))


def _onPlaced(args):
    name = args.get("fullName")
    if name not in HingedDoors.BLOCKS:
        return
    pos, dimensionId = (int(args["x"]), int(args["y"]), int(args["z"])), args["dimensionId"]
    states = _states(pos, dimensionId)
    if HingedDoors.isUpper(states) or _name(_above(pos), dimensionId) != "minecraft:air":
        return
    upper = dict(states)
    upper[HingedDoors.STATE_UPPER] = True
    aux = compFactory.CreateBlockState(levelId).GetBlockAuxValueFromStates(name, upper)
    if aux is not None and aux >= 0:
        compFactory.CreateBlockInfo(levelId).SetBlockNew(_above(pos), {"name": name, "aux": aux}, 0, dimensionId)


def _isUse(ctx):
    return (ctx.blockName in HingedDoors.BLOCKS and ctx.handItemName != HingedDoors.WRENCH
            and not (ctx.sneaking and not ctx.isEmpty))


def _use(ctx):
    lower, _name_, states = _door(tuple(int(v) for v in ctx.blockPos), ctx.dimensionId)
    if lower is None:
        return True
    if not checkCooldown(ctx.playerId, ("railways_hinged_door", lower, ctx.dimensionId), USE_COOLDOWN):
        return True
    opened = not HingedDoors.isOpen(states)
    _writeBoth(lower, ctx.dimensionId, {HingedDoors.STATE_OPEN: opened})
    _playDoorSound(lower, ctx.dimensionId, opened)
    return True


def _isWrench(ctx):
    return ctx.handItemName == HingedDoors.WRENCH and ctx.blockName in HingedDoors.BLOCKS


def _wrench(ctx):
    if not mayBuild(serverApi, ctx.playerId):
        return None
    lower, name, states = _door(tuple(int(v) for v in ctx.blockPos), ctx.dimensionId)
    if lower is None:
        return True
    if not checkCooldown(ctx.playerId, ("railways_hinged_door", lower, ctx.dimensionId)):
        return True
    if not ctx.sneaking:
        _writeBoth(lower, ctx.dimensionId, {HingedDoors.STATE_WINDOWED: not states.get(HingedDoors.STATE_WINDOWED)})
        return True
    if compFactory.CreateGame(levelId).GetPlayerGameType(ctx.playerId) != _CREATIVE:
        giveItemToPlayer(ctx.playerId, {"newItemName": name, "newAuxValue": 0, "count": 1}, ctx.dimensionId)
    playBlockDestroyEffect(lower, name, 0, ctx.dimensionId)
    _removeQuietly(_above(lower), ctx.dimensionId)
    _removeQuietly(lower, ctx.dimensionId)
    _playWrenchRemoveSound(lower, dimensionId=ctx.dimensionId)
    return True


def repaintOtherHalf(pos, dimensionId, oldName, newName):
    if oldName not in HingedDoors.BLOCKS or newName not in HingedDoors.BLOCKS:
        return None
    upper = HingedDoors.isUpper(_states(pos, dimensionId))
    other = _below(pos) if upper else _above(pos)
    if not _half(other, dimensionId, oldName, not upper):
        return None
    aux = _block(other, dimensionId).get("aux", 0)
    if not compFactory.CreateBlockInfo(levelId).SetBlockNew(other, {"name": newName, "aux": aux}, 0, dimensionId):
        return None
    return other


def _hasSignal(pos, dimensionId):
    redstone = _redstone[0]
    for face, offset in zip(("down", "up", "north", "south", "west", "east"), _OFFSETS):
        if redstone is not None:
            if redstone.inputFrom(pos, dimensionId, face) > 0:
                return True
        elif compFactory.CreateRedStone(levelId).GetStrength(
                (pos[0] + offset[0], pos[1] + offset[1], pos[2] + offset[2]), dimensionId) > 0:
            return True
    return False


def refreshPowered(pos, dimensionId):
    lower, _name_, states = _door(pos, dimensionId)
    if lower is None:
        return False
    patch = HingedDoors.poweredPatch(states, _hasSignal(lower, dimensionId) or _hasSignal(_above(lower), dimensionId))
    if patch is None:
        return False
    _writeBoth(lower, dimensionId, patch)
    if patch[HingedDoors.STATE_OPEN] != HingedDoors.isOpen(states):
        _playDoorSound(lower, dimensionId, patch[HingedDoors.STATE_OPEN])
    return True


def _onNeighborChanged(args):
    if args.get("blockName") in HingedDoors.BLOCKS:
        refreshPowered((args["posX"], args["posY"], args["posZ"]), args["dimensionId"])


def _onStrengthChanged(args):
    if args.get("blockName") in HingedDoors.BLOCKS:
        refreshPowered((args["posX"], args["posY"], args["posZ"]), args["dimensionId"])


def _removeQuietly(pos, dimensionId):
    key = (tuple(pos), dimensionId)
    _cascade.add(key)
    compFactory.CreateBlockInfo(levelId).SetBlockNew(key[0], AIR, 0, dimensionId)
    compFactory.CreateGame(levelId).AddTimer(0.0, _cascade.discard, key)


def _onTryDestroy(args):
    if args.get("fullName") in HingedDoors.BLOCKS:
        _breakers[((int(args["x"]), int(args["y"]), int(args["z"])), args["dimensionId"])] = args.get("playerId")


def _onRemoved(args):
    name = args.get("fullName") or args.get("blockName")
    if name not in HingedDoors.BLOCKS:
        return
    pos = (int(args["x"]), int(args["y"]), int(args["z"]))
    dimensionId = args.get("dimension", args.get("dimensionId", 0))
    states = compFactory.CreateBlockState(levelId).GetBlockStatesFromAuxValue(name, int(args.get("auxValue", 0) or 0)) or {}
    compFactory.CreateGame(levelId).AddTimer(0.0, _settleRemoved, pos, dimensionId, name, HingedDoors.isUpper(states))


def _settleRemoved(pos, dimensionId, name, upper):
    key = (pos, dimensionId)
    breaker = _breakers.pop(key, None)
    if key in _cascade:
        _cascade.discard(key)
        return
    current = _name(pos, dimensionId)
    if current in HingedDoors.BLOCKS and HingedDoors.isUpper(_states(pos, dimensionId)) == upper:
        return
    other = _below(pos) if upper else _above(pos)
    if not _half(other, dimensionId, name, not upper):
        return
    _removeQuietly(other, dimensionId)
    if upper and not (breaker and compFactory.CreateGame(levelId).GetPlayerGameType(breaker) == _CREATIVE):
        compFactory.CreateItem(levelId).SpawnItemToLevel({"newItemName": name, "newAuxValue": 0, "count": 1},
                                                         dimensionId, (other[0] + 0.5, other[1] + 0.5, other[2] + 0.5))
