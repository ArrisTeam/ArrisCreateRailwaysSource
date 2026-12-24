# -*- coding: utf-8 -*-

from ..CreateSDK.Ecs import Component, Field
from .SmokeStacks import DIESEL, TOGGLEABLE

COMPONENT = "RailwaysSmokeStackComponent"


class RailwaysSmokeStackComponent(Component):
    color = Field(default=-1, persistent=True, synced=True)
    soul = Field(default=False, persistent=True, synced=True)
    height = Field(default=0, synced=True)
    enabled = Field(default=True, synced=True)
    facing = Field(default=1, synced=True)


def registerBlocks(ext):
    ext.registerComponent(RailwaysSmokeStackComponent)
    for name in sorted(TOGGLEABLE):
        ext.registerBlock(name, components=[(RailwaysSmokeStackComponent,)])


def hideMountedFan(ctx, visualCapability):
    if not (ctx.hasCapability(visualCapability) and ctx.hasCapability("contraption_palette_block_poses")):
        return False
    ctx.ext.contraptions.registerPaletteBlockPose([DIESEL], _hiddenFan)
    return True


def _hiddenFan(states):
    return {"hidden": True}
