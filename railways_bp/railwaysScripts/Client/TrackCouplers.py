# -*- coding: utf-8 -*-

from ..CreateSDK.Ecs import registerSystem
from ..CreateSDK.TrackTargets import TARGETING_ITEMS
from ..Shared import ClientSettings, TrackCouplers
from ..Shared.TrackCouplerEcs import COMPONENT, SECONDARY, registerBlocks, registerValueBoxes
from . import Settings
from .TrackOverlays import TARGET_COMPONENT, TrackOverlaySystem

SYSTEM_PRIORITY = 547


def registerTrackCouplersClient(ctx):
    registerBlocks(ctx.ext)
    registerValueBoxes(ctx.ext)
    TARGETING_ITEMS[TrackCouplers.BLOCK] = TrackCouplers.POINT_TYPE
    registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysTrackCouplerOverlaySystem)
    if ctx.hasCapability("goggle_info_providers"):
        ctx.ext.goggles.registerProvider(TrackCouplers.BLOCK, _goggles)
    if ctx.hasCapability("clipboard_settings"):
        ctx.ext.clipboard.registerSettings(TrackCouplers.BLOCK, (TrackCouplers.CLIPBOARD_KEY,))


def _goggles(ctx):
    entity = ctx["entity"]
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    if not ctx["wearingGoggles"] or comp is None:
        return None
    text = TrackCouplers.trainName
    problem = text(comp.problem) if Settings.isEnabled(ClientSettings.COUPLER_DEBUG) else ""
    return {"rows": TrackCouplers.goggleRows(text(comp.mode), text(comp.train1), text(comp.train2), text(comp.operation),
                                             text(comp.error), problem)}


class RailwaysTrackCouplerOverlaySystem(TrackOverlaySystem):
    requiredComponents = [COMPONENT, TARGET_COMPONENT, SECONDARY]
    ENTITY = TrackCouplers.OVERLAY_ENTITY
    POINT_TYPE = TrackCouplers.POINT_TYPE
    ITEMS = (TrackCouplers.BLOCK,)
    TARGETS = (TARGET_COMPONENT, SECONDARY)
    PREVIEW_INDEX = TrackCouplers.OVERLAY_BOTH

    def indexOf(self, entity):
        comp = entity.getComponent(COMPONENT)
        return TrackCouplers.overlayIndex(bool(comp.pointsOk), TrackCouplers.trainName(comp.mode))

    def shapeOf(self, entity, name):
        comp = entity.getComponent(COMPONENT)
        return TrackCouplers.trainName(comp.shape1 if name == TARGET_COMPONENT else comp.shape2)
