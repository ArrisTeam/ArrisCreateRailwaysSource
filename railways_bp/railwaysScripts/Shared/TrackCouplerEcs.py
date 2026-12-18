# -*- coding: utf-8 -*-

from ..CreateSDK.Components import TrackTargetComponent
from ..CreateSDK.Ecs import Component, Field
from . import TrackCouplers
from .TrackCouplers import BLOCK, BOTH, NONE, POINT_TYPE, SPACING_DEFAULT

COMPONENT = "RailwaysTrackCouplerComponent"
SECONDARY = "RailwaysCouplerSecondaryComponent"


class RailwaysCouplerSecondaryComponent(TrackTargetComponent):
    primaryId = Field(default="", persistent=True)


class RailwaysTrackCouplerComponent(Component):
    spacing = Field(default=SPACING_DEFAULT, persistent=True, synced=True)
    powered = Field(default=False, persistent=True)
    mode = Field(default=BOTH, synced=True)
    operation = Field(default=NONE, synced=True)
    train1 = Field(default="", synced=True)
    train2 = Field(default="", synced=True)
    pointsOk = Field(default=False, synced=True)
    error = Field(default="", synced=True)
    problem = Field(default="", synced=True)
    shape1 = Field(default="", synced=True)
    shape2 = Field(default="", synced=True)


def _onSetSpacing(blockPos, dimensionId, value, playerId):
    from ..Server.TrackCouplers import onSetSpacing
    return onSetSpacing(blockPos, dimensionId, value, playerId)


def registerValueBoxes(ext):
    if not ext.hasCapability("value_box_scroll"):
        return
    boxes = ext.valueBoxes
    spacing = boxes.box(
        "edge_spacing", boxes.SCROLL, location=(8, 8, 16.05), sideActive=(0, 1), needsWrench=True,
        bounds=(TrackCouplers.SPACING_MIN, TrackCouplers.SPACING_MAX), title=TrackCouplers.TEXTS["coupler.edge_spacing"],
        text=TrackCouplers.spacingText, readout=TrackCouplers.spacingText, hit=boxes.HIT_SLOT,
        value=lambda view: view.value(COMPONENT, "spacing", SPACING_DEFAULT),
        default=SPACING_DEFAULT, onSet=_onSetSpacing)
    boxes.register([BLOCK], [spacing])


def registerBlocks(ext):
    ext.registerComponent(RailwaysCouplerSecondaryComponent)
    ext.registerComponent(RailwaysTrackCouplerComponent)
    ext.registerBlock(BLOCK, components=[(TrackTargetComponent, POINT_TYPE), (RailwaysCouplerSecondaryComponent, POINT_TYPE),
                                         (RailwaysTrackCouplerComponent,)])
