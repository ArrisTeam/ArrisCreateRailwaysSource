# -*- coding: utf-8 -*-

import uuid

from ..CreateSDK.BlockFx import playBlockDestroyEffect
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Placements import PlacementRules
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.ServerWorldAccess import ServerWorld
from ..CreateSDK.TrackBuffers import (MANAGER, MESSAGES, EdgePointType, SingleBlockEntityEdgePoint, _lookVec, _tip,
                                      addObstacleType, getMaterialAt, getNearestTrackAxis, getShapeAt, playDenySound,
                                      trackTypeOf, withGraphLocation)
from ..CreateSDK.Wrenching import _playWrenchRotateSound
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import TrackBuffers
from ..Shared.TrackBufferEcs import COMPONENT, registerBlocks
from ..Shared.Tracks import MONORAIL_TRACK

compFactory = serverApi.GetEngineCompFactory()
WRENCH = "create:wrench"
TARGET_COMPONENT = "TrackTargetComponent"
SYSTEM_PRIORITY = 41
_CREATIVE = 1
_ADVENTURE = 2
_pending = {}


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
        place = decision["pos"]
        _pending[(dimensionId, place)] = (decision["front"], decision["track"], decision["hanging"], decision["style"])
        if decision["block"] == self.BLOCK_ID and place == pos:
            args["auxData"] = decision["aux"]
            return
        args["cancel"] = True
        compFactory.CreateGame(levelId).AddTimer(0.0, _placeOther, playerId, dimensionId, place, decision["block"],
                                                 decision["aux"])


def _locate(dimensionId, pos, face):
    offset = TrackBuffers.FACE_OFFSET.get(face)
    if offset is not None:
        clicked = tuple(pos[i] - offset[i] for i in range(3))
        if getShapeAt(dimensionId, clicked) and trackTypeOf(getMaterialAt(dimensionId, clicked)) == MONORAIL_TRACK:
            up, hanging, style = TrackBuffers.monoPlacement(face)
            place = tuple(clicked[i] + up[i] for i in range(3))
            return clicked, place, tuple(-v for v in up), hanging, style
    return (pos[0], pos[1] - 1, pos[2]), tuple(pos), (0, -1, 0), False, 0


def placementFor(playerId, dimensionId, pos, face=1):
    track, place, toTrack, hanging, style = _locate(dimensionId, pos, face)
    shape = getShapeAt(dimensionId, track)
    if shape is None:
        return None
    if shape not in TrackBuffers.OK_SHAPES:
        _deny(playerId, TrackBuffers.TEXTS["buffer.invalid_shape"], track, dimensionId)
        return None
    axis, positive = getNearestTrackAxis(shape, _lookVec(playerId))
    facing, front = TrackBuffers.placement(axis, positive)
    feedback, _location = withGraphLocation(MANAGER, dimensionId, track, front, None, TrackBuffers.POINT_TYPE)
    if feedback is not None:
        _deny(playerId, MESSAGES.get(feedback, feedback), track, dimensionId)
        return None
    block = TrackBuffers.blockForTrack(trackTypeOf(getMaterialAt(dimensionId, track)))
    aux = compFactory.CreateBlockState(levelId).GetBlockAuxValueFromStates(block, {TrackBuffers.STATE_FACING: facing})
    if aux is None or aux < 0:
        return None
    return {"block": block, "aux": aux, "front": front, "pos": place, "track": toTrack, "hanging": hanging, "style": style}


def _deny(playerId, text, pos, dimensionId):
    if playerId:
        _tip(playerId, text)
    playDenySound(pos, dimensionId=dimensionId)


def _placeOther(playerId, dimensionId, pos, block, aux):
    itemComp = compFactory.CreateItem(playerId) if playerId and \
        compFactory.CreateGame(levelId).GetPlayerGameType(playerId) != _CREATIVE else None
    slot = itemComp.GetSelectSlotId() if itemComp is not None else 0
    held = itemComp.GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.INVENTORY, slot) if itemComp is not None else None
    paid = itemComp is None or bool(held and held.get("newItemName") == TrackBuffers.STANDARD and held.get("count", 0) > 0)
    blockInfo = compFactory.CreateBlockInfo(levelId)
    current = blockInfo.GetBlockNew(pos, dimensionId) or {}
    if not paid or current.get("name", "minecraft:air") not in ("minecraft:air", "") or \
            not blockInfo.SetBlockNew(pos, {"name": block, "aux": aux}, 0, dimensionId):
        _pending.pop((dimensionId, pos), None)
        return
    if itemComp is not None:
        itemComp.SetInvItemNum(slot, held["count"] - 1)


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
    if pending is None:
        return
    front, toTrack, hanging, style = pending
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
    if not ctx.deployer and compFactory.CreateGame(levelId).GetPlayerGameType(ctx.playerId) == _ADVENTURE:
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
    pos = tuple(int(v) for v in ctx.blockPos)
    entity = ServerWorld().getEntityByPos(pos, ctx.dimensionId)
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    if comp is None:
        return True
    if not checkCooldown(ctx.playerId, ("railways_buffer_wrench", pos, ctx.dimensionId)):
        return True
    facing = _facing(pos, ctx.dimensionId) or comp.facing
    kind, value = TrackBuffers.wrenchChange(ctx.blockName, facing, int(comp.style), int(ctx.clickedFace))
    if kind == "style":
        comp.style = value
    elif compFactory.CreateBlockState(levelId).SetBlockStates(pos, {TrackBuffers.STATE_FACING: value}, ctx.dimensionId):
        comp.facing = value
    _playWrenchRotateSound(pos, dimensionId=ctx.dimensionId)
    return True


def registerTrackBuffers(ctx):
    registerBlocks(ctx.ext)
    EdgePointType.register(TrackBuffers.POINT_TYPE, RailwaysTrackBuffer)
    addObstacleType(TrackBuffers.POINT_TYPE)
    type("RailwaysTrackBufferPlacement_buffer", (RailwaysTrackBufferPlacement,), {"BLOCK_ID": TrackBuffers.STANDARD})
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysTrackBufferSystem)
    _registerHandler(80, _isWrench, _wrench)
    _registerHandler(0, _isUse, _onUse, True)
