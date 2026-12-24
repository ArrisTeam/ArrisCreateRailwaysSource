# -*- coding: utf-8 -*-

import random

from ..ArrisKit.Server.PlayerItems import giveItemToPlayer
from ..ArrisKit.Server.WorldFx import playWorldSound
from ..CreateSDK.BlockFx import playBlockDestroyEffect
from ..CreateSDK.BlockSupport import hasSolidSide
from ..CreateSDK.CollisionShapes import FULL, classify
from ..CreateSDK.HingedDoorFamily import addHingedDoor
from ..CreateSDK.Placements import PlacementRules
from ..CreateSDK.Replaceable import VANILLA_REPLACEABLE_BLOCKS
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.ServerRedstone import registerHandler
from ..CreateSDK.SlidingDoors import doorLocalClick, facingFromCardinal, hingeForPlacement, placementSides
from ..CreateSDK.Wrenching import _playWrenchRemoveSound, mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import DeployerPlayer, HingedDoors
from . import ChunkWarmup, NeighborSignal
from .EventListen import listenServerEvent
from .HandSwing import NO_SWING
from .NeighborSignal import hasSignal

compFactory = serverApi.GetEngineCompFactory()
AIR = {"name": "minecraft:air", "aux": 0}
_CREATIVE = 1
USE_COOLDOWN = 0.25
WRENCH_PRIORITY = 60
_FULL_SUPPORT = frozenset(("minecraft:soul_sand", "minecraft:mud"))
_cascade = set()
_breakers = {}


class RailwaysHingedDoorPlacement(PlacementRules):

    BLOCK_ID = ""

    def onPlace(self, args):
        pos = (int(args["x"]), int(args["y"]), int(args["z"]))
        dimensionId = args["dimensionId"]
        if not _fits(pos, dimensionId):
            args["cancel"] = True
            return
        blockState = compFactory.CreateBlockState(levelId)
        states = dict(blockState.GetBlockStatesFromAuxValue(self.BLOCK_ID, int(args.get("auxData", 0) or 0)) or {})
        if not _placedStates(self.BLOCK_ID, pos, dimensionId, states, args):
            return
        aux = blockState.GetBlockAuxValueFromStates(self.BLOCK_ID, states)
        if aux is not None and aux >= 0:
            args["auxData"] = aux


def registerHingedDoorFamily(ctx):
    for name in sorted(HingedDoors.BLOCKS):
        addHingedDoor(name, HingedDoors.STATE_OPEN, HingedDoors.STATE_UPPER, HingedDoors.STATE_HINGE, HingedDoors.STATE_FACING)


def registerHingedDoors(ctx):
    for name in sorted(HingedDoors.BLOCKS):
        type("RailwaysHingedDoorPlacement_" + name.split(":", 1)[1], (RailwaysHingedDoorPlacement,), {"BLOCK_ID": name})
    NeighborSignal.connect(ctx)
    ChunkWarmup.clear()
    if ctx.hasCapability("redstone_signals"):
        for name in sorted(HingedDoors.BLOCKS):
            ctx.ext.redstone.registerConsumerBlock(name)
    _registerHandler(WRENCH_PRIORITY, _isWrench, _wrench)
    _registerHandler(0, _isUse, _use, True)
    listenServerEvent("EntityPlaceBlockAfterServerEvent", _onPlaced)
    listenServerEvent("BlockNeighborChangedServerEvent", _onNeighborChanged)
    registerHandler("BlockStrengthChangedServerEvent")(_onStrengthChanged)
    listenServerEvent("ServerPlayerTryDestroyBlockEvent", _onTryDestroy)
    listenServerEvent("BlockRemoveServerEvent", _onRemoved)
    if ctx.hasCapability("deployer_placed_block"):
        for name in sorted(HingedDoors.BLOCKS):
            ctx.ext.deployers.registerPlacedBlock(name, _deployerPlaced)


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
    ChunkWarmup.wrote(lower, dimensionId)


def _playDoorSound(lower, dimensionId, opened):
    sound = HingedDoors.SOUND_OPEN if opened else HingedDoors.SOUND_CLOSE
    playWorldSound(sound, (lower[0] + 0.5, lower[1] + 0.5, lower[2] + 0.5), dimensionId, 1.0, 0.9 + random.random() * 0.1)


def _supported(pos, dimensionId):
    name = _name(_below(pos), dimensionId)
    return name in _FULL_SUPPORT or bool(hasSolidSide(_below(pos), dimensionId, "up", name))


def _fits(pos, dimensionId):
    return _name(_above(pos), dimensionId) in VANILLA_REPLACEABLE_BLOCKS and _supported(pos, dimensionId)


def _placedStates(name, pos, dimensionId, states, args):
    facing = facingFromCardinal(states.get(HingedDoors.STATE_FACING))
    if facing is None:
        return False
    powered = hasSignal(pos, dimensionId) or hasSignal(_above(pos), dimensionId)
    states.update({HingedDoors.STATE_HINGE: _hinge(name, pos, dimensionId, facing, args), HingedDoors.STATE_UPPER: False,
                   HingedDoors.STATE_OPEN: powered, HingedDoors.STATE_POWERED: powered, HingedDoors.STATE_WINDOWED: False})
    return True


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
    _placeUpper(name, (int(args["x"]), int(args["y"]), int(args["z"])), args["dimensionId"])


def _placeUpper(name, pos, dimensionId):
    states = _states(pos, dimensionId)
    if HingedDoors.isUpper(states) or _name(_above(pos), dimensionId) not in VANILLA_REPLACEABLE_BLOCKS:
        return
    upper = dict(states)
    upper[HingedDoors.STATE_UPPER] = True
    aux = compFactory.CreateBlockState(levelId).GetBlockAuxValueFromStates(name, upper)
    if aux is not None and aux >= 0:
        compFactory.CreateBlockInfo(levelId).SetBlockNew(_above(pos), {"name": name, "aux": aux}, 0, dimensionId)


def _deployerPlaced(ctx):
    name, pos, dimensionId = ctx.blockName, tuple(ctx.pos), ctx.dimensionId
    if not _fits(pos, dimensionId):
        if hasattr(ctx, "refuse"):
            ctx.refuse()
        else:
            _removeQuietly(pos, dimensionId)
            _dropDoor(name, pos, dimensionId)
        return
    states = dict(_states(pos, dimensionId))
    states[HingedDoors.STATE_FACING] = DeployerPlayer.facingOf(ctx.face)
    click = DeployerPlayer.CLICK
    if _placedStates(name, pos, dimensionId, states, {"face": ctx.face, "clickX": click, "clickY": click, "clickZ": click}):
        compFactory.CreateBlockState(levelId).SetBlockStates(pos, states, dimensionId)
    _placeUpper(name, pos, dimensionId)


def _isUse(ctx):
    return (ctx.blockName in HingedDoors.BLOCKS and ctx.handItemName != HingedDoors.WRENCH
            and not (ctx.sneaking and not ctx.isEmpty))


def _use(ctx):
    lower, _name_, states = _door(tuple(int(v) for v in ctx.blockPos), ctx.dimensionId)
    if lower is None or not checkCooldown(ctx.playerId, ("railways_hinged_door", lower, ctx.dimensionId), USE_COOLDOWN):
        return NO_SWING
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
    if lower is None or not checkCooldown(ctx.playerId, ("railways_hinged_door", lower, ctx.dimensionId)):
        return NO_SWING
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


def refreshPowered(pos, dimensionId, powered=None, sure=False):
    lower, _name_, states = _door(pos, dimensionId)
    if lower is None:
        return False
    if powered is None:
        powered = hasSignal(lower, dimensionId) or hasSignal(_above(lower), dimensionId)
    patch = HingedDoors.poweredPatch(states, powered)
    if patch is None or not (powered or sure) and ChunkWarmup.deferred(lower, dimensionId, _settlePower):
        return False
    _writeBoth(lower, dimensionId, patch)
    if patch[HingedDoors.STATE_OPEN] != HingedDoors.isOpen(states):
        _playDoorSound(lower, dimensionId, patch[HingedDoors.STATE_OPEN])
    return True


def _settlePower(pos, dimensionId):
    if _door(pos, dimensionId)[0] is not None and not ChunkWarmup.waiting(pos, dimensionId, _settlePower):
        refreshPowered(pos, dimensionId, sure=True)


def _onNeighborChanged(args):
    if args.get("blockName") not in HingedDoors.BLOCKS:
        return
    if args.get("toBlockName") in HingedDoors.BLOCKS and args.get("fromBlockName") == args.get("toBlockName"):
        return
    pos, dimensionId = (args["posX"], args["posY"], args["posZ"]), args["dimensionId"]
    sure = ChunkWarmup.certain(args)
    if refreshPowered(pos, dimensionId, sure=sure) and sure:
        ChunkWarmup.followed(pos, dimensionId)
    if (args.get("neighborPosX"), args.get("neighborPosY"), args.get("neighborPosZ")) == _below(pos):
        compFactory.CreateGame(levelId).AddTimer(0.0, _settleSupport, pos, dimensionId)


def _onStrengthChanged(args):
    if args.get("blockName") not in HingedDoors.BLOCKS:
        return
    pos, dimensionId = (args["posX"], args["posY"], args["posZ"]), args["dimensionId"]
    powered = int(args.get("newStrength", 0)) > 0
    lost = not powered and int(args.get("oldStrength", 1)) > 0
    lower, _name_, states = _door(pos, dimensionId)
    if lower is None or ChunkWarmup.blinking(lower, dimensionId):
        return
    if (powered or lost) and bool(states.get(HingedDoors.STATE_POWERED)) == powered:
        return
    if not refreshPowered(lower, dimensionId, sure=lost) and (powered or lost):
        judge = ChunkWarmup.unseen if powered else ChunkWarmup.blinked
        judge([lower, _above(lower)], dimensionId, refreshPowered, _settlePower)


def _settleSupport(pos, dimensionId):
    lower, name, _states_ = _door(pos, dimensionId)
    if lower != pos or _supported(lower, dimensionId):
        return
    playBlockDestroyEffect(lower, name, 0, dimensionId)
    _removeQuietly(_above(lower), dimensionId)
    _removeQuietly(lower, dimensionId)
    _dropDoor(name, lower, dimensionId)


def _dropDoor(name, pos, dimensionId):
    compFactory.CreateItem(levelId).SpawnItemToLevel({"newItemName": name, "newAuxValue": 0, "count": 1},
                                                     dimensionId, (pos[0] + 0.5, pos[1] + 0.5, pos[2] + 0.5))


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
        _dropDoor(name, other, dimensionId)
