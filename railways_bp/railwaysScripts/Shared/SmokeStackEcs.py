# -*- coding: utf-8 -*-

from ..CreateSDK.Ecs import Component, Field
from .SmokeStacks import TOGGLEABLE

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
