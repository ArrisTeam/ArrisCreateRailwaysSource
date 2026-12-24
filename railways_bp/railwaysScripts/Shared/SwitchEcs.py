# -*- coding: utf-8 -*-

from ..CreateSDK.Components import TrackTargetComponent
from ..CreateSDK.Ecs import Component, Field
from .Switches import BLOCKS, MANUAL, NORMAL, POINT_TYPE, facingBoneYaw

COMPONENT = "RailwaysSwitchComponent"
EXIT_BITS = {"normal": 1, "reverse_left": 2, "reverse_right": 4}


class RailwaysSwitchComponent(Component):
    state = Field(default=NORMAL, synced=True)
    exits = Field(default=0, synced=True)
    locked = Field(default=False, persistent=True, synced=True)
    facing = Field(default="south", synced=True)
    autoMode = Field(default=MANUAL, persistent=True, synced=True)
    power = Field(default=0, persistent=True)


def registerBlocks(ext):
    ext.registerComponent(RailwaysSwitchComponent)
    for block in BLOCKS:
        ext.registerBlock(block, components=[(TrackTargetComponent, POINT_TYPE), (RailwaysSwitchComponent,)])


def poseMountedTile(ctx):
    if not ctx.hasCapability("contraption_palette_block_poses"):
        return False
    ctx.ext.contraptions.registerPaletteBlockPose(sorted(BLOCKS), _facingPose)
    return True


def _facingPose(states):
    return 0.0, facingBoneYaw(str(states.get("minecraft:cardinal_direction"))), 0.0
