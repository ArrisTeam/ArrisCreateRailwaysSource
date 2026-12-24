# -*- coding: utf-8 -*-

from ..CreateSDK.Components import TrackTargetComponent
from ..CreateSDK.Ecs import Component, Field
from ..CreateSDK.TrackTargets import addPreviewItem
from .TrackBuffers import BLOCKS, POINT_TYPE, STANDARD

COMPONENT = "RailwaysTrackBufferComponent"


class RailwaysTrackBufferComponent(Component):
    facing = Field(default="north", synced=True)
    style = Field(default=0, persistent=True, synced=True)
    color = Field(default=-1, persistent=True, synced=True)
    planks = Field(default=0, persistent=True, synced=True)
    hanging = Field(default=False, persistent=True, synced=True)


def registerBlocks(ext):
    ext.registerComponent(RailwaysTrackBufferComponent)
    for block in BLOCKS:
        ext.registerBlock(block, components=[(TrackTargetComponent, POINT_TYPE), (RailwaysTrackBufferComponent,)])
    if addPreviewItem:
        addPreviewItem(STANDARD, POINT_TYPE)


def replaceMountedTiles(ctx):
    if not (ctx.hasCapability("contraption_mounted_visuals") and ctx.hasCapability("contraption_palette_block_poses")):
        return False
    ctx.ext.contraptions.registerPaletteBlockPose(list(BLOCKS), _hiddenTile)
    return True


def _hiddenTile(states):
    return {"hidden": True}
