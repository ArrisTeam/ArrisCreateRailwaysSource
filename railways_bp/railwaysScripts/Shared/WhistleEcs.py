# -*- coding: utf-8 -*-

from ..CreateSDK.Components import TrackTargetComponent
from ..CreateSDK.Ecs import Component, Field
from .Whistles import FLAG

COMPONENT = "RailwaysWhistleFlagComponent"
STATION_POINT = "create:station"


class RailwaysWhistleFlagComponent(Component):

    tickedOnce = Field(default=False)
    named = Field(default=False)


def registerFlag(ctx):
    ctx.ext.registerComponent(RailwaysWhistleFlagComponent)
    ctx.ext.registerBlock(FLAG, components=[(TrackTargetComponent, STATION_POINT), (RailwaysWhistleFlagComponent,)])
