# -*- coding: utf-8 -*-

from ..CreateSDK.ClientInteractions import isShifting, registerBlockUseInterceptor
from ..CreateSDK.Ecs import System, registerSystem
from ..QuModLibs.Client import clientApi
from ..Shared import TrackBuffers
from ..Shared.TrackBufferEcs import COMPONENT, registerBlocks, replaceMountedTiles
from .Switches import push

SYSTEM_PRIORITY = 547
CHECK_FRAMES = 10


def registerTrackBuffersClient(ctx):
    registerBlocks(ctx.ext)
    registerBlockUseInterceptor(_claims)
    registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysTrackBufferVisualSystem)
    if replaceMountedTiles(ctx):
        ctx.ext.contraptions.registerMountedVisual(list(TrackBuffers.BLOCKS), mountedProvider)


def mountedProvider(view):
    look = view.data or {}
    yaw = TrackBuffers.facingBoneYaw(str((view.states or {}).get(TrackBuffers.STATE_FACING, "north")))
    return [{"entityType": TrackBuffers.mountedEntityOf(view.blockName), "core": (0.0, yaw, 0.0),
             "molang": {"query.mod.bf_style": float(look.get("style", 0)), "query.mod.bf_color": float(look.get("color", -1)),
                        "query.mod.bf_planks": float(look.get("planks", 0)),
                        "query.mod.bf_ud": 1.0 if look.get("hanging") else 0.0}}]


def _claims(args):
    blockName = args.get("blockName")
    if blockName not in TrackBuffers.STYLES or isShifting():
        return False
    held = clientApi.GetEngineCompFactory().CreateItem(clientApi.GetLocalPlayerId()).GetCarriedItem()
    if not held or held.get("count", 0) <= 0:
        return False
    return TrackBuffers.claimsUse(blockName, held.get("newItemName") or "")


def wanted(comp):
    return (
        ("variable.bf_style", float(int(comp.style or 0))),
        ("variable.bf_color", float(int(comp.color if comp.color is not None else -1))),
        ("variable.bf_planks", float(int(comp.planks or 0))),
        ("variable.bf_ud", 1.0 if comp.hanging else 0.0),
        ("variable.facing_ry", TrackBuffers.facingBoneYaw(str(comp.facing))),
        ("variable.set", 1.0),
    )


class RailwaysTrackBufferVisualSystem(System):
    requiredComponents = [COMPONENT]

    def __init__(self, world):
        super(RailwaysTrackBufferVisualSystem, self).__init__(world)
        self._written = {}
        self._frame = 0

    def onEntityRemoved(self, entity):
        self._written.pop(entity.id, None)
        super(RailwaysTrackBufferVisualSystem, self).onEntityRemoved(entity)

    def onEntitySilentRemoved(self, entity):
        self._written.pop(entity.id, None)
        super(RailwaysTrackBufferVisualSystem, self).onEntitySilentRemoved(entity)

    def onDimensionChanged(self, toDimensionId):
        self._written = {}

    def update(self, dt=0):
        self._frame += 1
        check = self._frame % CHECK_FRAMES == 0
        info = None
        for entity in list(self._matchedEntities):
            comp = entity.getComponent(COMPONENT)
            if comp is None or not entity.active or entity.blockPos is None:
                continue
            values = wanted(comp)
            previous = self._written.get(entity.id)
            if previous == values and not check:
                continue
            if info is None:
                info = clientApi.GetEngineCompFactory().CreateBlockInfo(clientApi.GetLevelId())
            if push(info, tuple(int(v) for v in entity.blockPos), values, previous):
                self._written[entity.id] = values
