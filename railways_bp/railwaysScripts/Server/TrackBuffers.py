# -*- coding: utf-8 -*-

import uuid

from ..CreateSDK.BlockFx import playBlockDestroyEffect, playBlockPlaceSound
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Placements import PlacementRules
from ..CreateSDK.Replaceable import VANILLA_REPLACEABLE_BLOCKS, isReplaceableName
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.ServerWorldAccess import ServerWorld
from ..CreateSDK.TrackBuffers import (MANAGER, MESSAGES, EdgePointType, SingleBlockEntityEdgePoint, _lookVec, _tip,
                                      addObstacleType, getMaterialAt, getNearestTrackAxis, getShapeAt, playDenySound,
                                      trackTypeOf, withGraphLocation)
from ..CreateSDK.TrackMaterialFamily import isTrackBlock
from ..CreateSDK.Unobstructed import isUnobstructed
from ..CreateSDK.Wrenching import _playWrenchRotateSound, mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import TrackBuffers
from ..Shared.TrackBufferEcs import COMPONENT, registerBlocks, replaceMountedTiles
from ..Shared.Tracks import MONORAIL_TRACK
from .HandSwing import NO_SWING
from .WaterCells import putBlock

compFactory = serverApi.GetEngineCompFactory()
WRENCH = "create:wrench"
TARGET_COMPONENT = "TrackTargetComponent"
SYSTEM_PRIORITY = 41
DEPLOYER_PRIORITY = 90
PLACE_SOUND = "minecraft:netherite_block"
_CREATIVE = 1
_pending = {}
PENDING_TICKS = 20
_clock = [0]


class RailwaysTrackBuffer(SingleBlockEntityEdgePoint):
    pass


class RailwaysTrackBufferPlacement(PlacementRules):

    BLOCK_ID = ""

    def onPlace(self, args):
        playerId = args.get("entityId", "")
        dimensionId = int(args.get("dimensionId", 0) or 0)
        pos = (int(args.get("x", 0)), int(args.get("y", 0)), int(args.get("z", 0)))
        decision = placementFor(playerId, dimensionId, pos, int(args.get("face", 1)))
        if decision is None:
            args["cancel"] = True
            return
        _remember(dimensionId, decision)
        if decision["block"] == self.BLOCK_ID and decision["pos"] == pos:
            args["auxData"] = decision["aux"]
            return
        args["cancel"] = True
        compFactory.CreateGame(levelId).AddTimer(0.0, _placeOther, playerId, dimensionId, decision["pos"], decision["block"],
                                                 decision["aux"])


def _remember(dimensionId, decision):
    for key in [key for key, value in _pending.items() if _expired(value)]:
        del _pending[key]
    _pending[(dimensionId, decision["pos"])] = (decision["front"], decision["track"], decision["hanging"], decision["style"],
                                                _clock[0])


def _expired(pending):
    return _clock[0] - pending[4] > PENDING_TICKS


def placementFor(playerId, dimensionId, pos, face=1):
    offset = TrackBuffers.FACE_OFFSET.get(face, (0, 1, 0))
    track = tuple(pos[i] - offset[i] for i in range(3))
    if not getShapeAt(dimensionId, track) or trackTypeOf(getMaterialAt(dimensionId, track)) != MONORAIL_TRACK:
        track, face = (pos[0], pos[1] - 1, pos[2]), 1
    return decide(dimensionId, track, face, _lookVec(playerId), playerId)


def decide(dimensionId, track, face, look, playerId=""):
    shape = getShapeAt(dimensionId, track)
    if shape is None:
        return None
    block = TrackBuffers.blockForTrack(trackTypeOf(getMaterialAt(dimensionId, track)))
    up, hanging, style = TrackBuffers.monoPlacement(face) if block == TrackBuffers.MONO else ((0, 1, 0), False, 0)
    axis, positive = getNearestTrackAxis(shape, look)
    facing, front = TrackBuffers.placement(axis, positive)
    feedback, _location = withGraphLocation(MANAGER, dimensionId, track, front, None, TrackBuffers.POINT_TYPE)
    if feedback is not None:
        _deny(playerId, MESSAGES.get(feedback, feedback), track, dimensionId)
        return None
    if shape not in TrackBuffers.OK_SHAPES:
        _deny(playerId, TrackBuffers.TEXTS["buffer.invalid_shape"], track, dimensionId)
        return None
    aux = compFactory.CreateBlockState(levelId).GetBlockAuxValueFromStates(block, {TrackBuffers.STATE_FACING: facing})
    if aux is None or aux < 0:
        return None
    return {"block": block, "aux": aux, "front": front, "pos": tuple(track[i] + up[i] for i in range(3)),
            "track": tuple(-v for v in up), "hanging": hanging, "style": style}


def _deny(playerId, text, pos, dimensionId):
    if playerId:
        _tip(playerId, text)
    playDenySound(pos, dimensionId=dimensionId, volume=0.5)


def _put(dimensionId, pos, block, aux):
    blockInfo = compFactory.CreateBlockInfo(levelId)
    current = (blockInfo.GetBlockNew(pos, dimensionId) or {}).get("name")
    if current not in VANILLA_REPLACEABLE_BLOCKS or not blockInfo.MayPlace(block, pos, 1, dimensionId) \
            or isUnobstructed and not isUnobstructed(block, aux, pos, dimensionId) or not putBlock(pos, block, aux, dimensionId):
        _pending.pop((dimensionId, pos), None)
        return False
    playBlockPlaceSound(pos, PLACE_SOUND, dimensionId=dimensionId)
    return True


def _placeOther(playerId, dimensionId, pos, block, aux):
    itemComp = compFactory.CreateItem(playerId) if playerId and \
        compFactory.CreateGame(levelId).GetPlayerGameType(playerId) != _CREATIVE else None
    slot = itemComp.GetSelectSlotId() if itemComp is not None else 0
    held = itemComp.GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.INVENTORY, slot) if itemComp is not None else None
    paid = itemComp is None or bool(held and held.get("newItemName") == TrackBuffers.STANDARD and held.get("count", 0) > 0)
    if not paid:
        _pending.pop((dimensionId, pos), None)
    elif _put(dimensionId, pos, block, aux) and itemComp is not None:
        itemComp.SetInvItemNum(slot, held["count"] - 1)


def _isDeployerPlace(ctx):
    return bool(ctx.deployer) and ctx.handItemName == TrackBuffers.STANDARD and (
        isTrackBlock(ctx.blockName) or ctx.blockName in VANILLA_REPLACEABLE_BLOCKS or isReplaceableName(ctx.blockName))


def _deployerPlace(ctx):
    if not isTrackBlock(ctx.blockName):
        return True
    face = int(ctx.clickedFace)
    look = tuple(-v for v in TrackBuffers.FACE_OFFSET.get(face, (0, 1, 0)))
    decision = decide(ctx.dimensionId, tuple(int(v) for v in ctx.blockPos), face, look)
    if decision is not None:
        _remember(ctx.dimensionId, decision)
        if _put(ctx.dimensionId, decision["pos"], decision["block"], decision["aux"]) and ctx.deployerConsume:
            ctx.deployerConsume()
    return True


class RailwaysTrackBufferSystem(System):
    requiredComponents = [COMPONENT, TARGET_COMPONENT]

    def __init__(self, world):
        super(RailwaysTrackBufferSystem, self).__init__(world)
        self._fresh = set()

    def onEntityAdded(self, entity):
        super(RailwaysTrackBufferSystem, self).onEntityAdded(entity)
        self._fresh.add(entity.id)

    def onEntityRemoved(self, entity):
        self._fresh.discard(entity.id)
        super(RailwaysTrackBufferSystem, self).onEntityRemoved(entity)

    def update(self, dt=0):
        _clock[0] += 1
        if not self._fresh:
            return
        for entity in list(self._matchedEntities):
            if entity.id in self._fresh and entity.active and entity.blockPos is not None:
                self._fresh.discard(entity.id)
                settle(entity)


def settle(entity):
    pos = tuple(int(v) for v in entity.blockPos)
    comp = entity.getComponent(COMPONENT)
    facing = _facing(pos, entity.dimensionId)
    if facing and comp.facing != facing:
        comp.facing = facing
    pending = _pending.pop((entity.dimensionId, pos), None)
    if pending is None or _expired(pending):
        return
    front, toTrack, hanging, style = pending[:4]
    if hanging:
        comp.hanging = True
    if style:
        comp.style = style
    target = entity.getComponent(TARGET_COMPONENT)
    target.pointType = TrackBuffers.POINT_TYPE
    if not target.pointId:
        target.pointId = uuid.uuid4().hex
    target.targetTrack = list(toTrack)
    target.targetDirection = bool(front)
    target.bezierTarget = []
    target.bezierSegment = -1
    target.migrationData = {}


def _facing(pos, dimensionId):
    states = compFactory.CreateBlockState(levelId).GetBlockStates(pos, dimensionId) or {}
    return states.get(TrackBuffers.STATE_FACING)


def _isUse(ctx):
    return not ctx.sneaking and TrackBuffers.claimsUse(ctx.blockName, ctx.handItemName or "")


def _onUse(ctx):
    if not ctx.deployer and not mayBuild(serverApi, ctx.playerId):
        return None
    pos = tuple(int(v) for v in ctx.blockPos)
    entity = ServerWorld().getEntityByPos(pos, ctx.dimensionId)
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    if comp is None:
        return None
    change = TrackBuffers.useChange(ctx.blockName, ctx.handItemName or "", int(comp.planks), int(comp.color))
    if change is None:
        return None
    for name, value in change.items():
        setattr(comp, name, value)
    playBlockDestroyEffect(pos, TrackBuffers.effectBlockOf(change), 0, ctx.dimensionId)
    return True


def _isWrench(ctx):
    return ctx.handItemName == WRENCH and not ctx.sneaking and ctx.blockName in TrackBuffers.STYLES


def _wrench(ctx):
    if not mayBuild(serverApi, ctx.playerId):
        return None
    pos = tuple(int(v) for v in ctx.blockPos)
    entity = ServerWorld().getEntityByPos(pos, ctx.dimensionId)
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    if comp is None or not checkCooldown(ctx.playerId, ("railways_buffer_wrench", pos, ctx.dimensionId)):
        return NO_SWING
    facing = _facing(pos, ctx.dimensionId) or comp.facing
    kind, value = TrackBuffers.wrenchChange(ctx.blockName, facing, int(comp.style), int(ctx.clickedFace))
    if kind == "style":
        comp.style = value
    elif compFactory.CreateBlockState(levelId).SetBlockStates(pos, {TrackBuffers.STATE_FACING: value}, ctx.dimensionId):
        comp.facing = value
    _playWrenchRotateSound(pos, dimensionId=ctx.dimensionId)
    return True


def describe(pos, dimensionId):
    entity = ServerWorld().getEntityByPos(tuple(int(v) for v in pos), dimensionId)
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    if comp is None:
        return None
    return {"style": int(comp.style), "color": int(comp.color), "planks": int(comp.planks), "hanging": bool(comp.hanging)}


def registerTrackBuffers(ctx):
    registerBlocks(ctx.ext)
    EdgePointType.register(TrackBuffers.POINT_TYPE, RailwaysTrackBuffer)
    addObstacleType(TrackBuffers.POINT_TYPE)
    type("RailwaysTrackBufferPlacement_buffer", (RailwaysTrackBufferPlacement,), {"BLOCK_ID": TrackBuffers.STANDARD})
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysTrackBufferSystem)
    _registerHandler(80, _isWrench, _wrench)
    _registerHandler(0, _isUse, _onUse, True)
    _registerHandler(DEPLOYER_PRIORITY, _isDeployerPlace, _deployerPlace, True)
    if ctx.hasCapability("movable_empty_collider"):
        for block in TrackBuffers.BLOCKS:
            ctx.ext.registerMovableEmptyCollider(block)
    if replaceMountedTiles(ctx):
        ctx.ext.contraptions.registerMountedVisualData(list(TrackBuffers.BLOCKS), describe)
