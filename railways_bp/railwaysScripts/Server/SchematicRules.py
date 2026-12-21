# -*- coding: utf-8 -*-

from ..CreateSDK.ItemConversions import ITEM_CONVERSIONS
from ..Shared import SmokeStacks, TrackBuffers, TrackCasing, Whistles

NO_ITEM = SmokeStacks.EXTENSIONS | frozenset((TrackBuffers.NARROW, TrackBuffers.WIDE, TrackBuffers.MONO))
SAFE_FIELDS = (("RailwaysTrackBufferComponent", ("style", "hanging")), ("RailwaysSwitchComponent", ("autoMode",)),
               ("RailwaysTrackCouplerComponent", ("spacing",)))


def registerSchematicRules(ctx):
    ITEM_CONVERSIONS.update(dict.fromkeys(NO_ITEM))
    if ctx.hasCapability("schematic_block_items"):
        ctx.ext.schematic.registerBlockItems({Whistles.FLAG: Whistles.ITEM})
    if ctx.hasCapability("schematic_block_rules"):
        ctx.ext.schematic.registerTechnicalBlocks([TrackCasing.COLLISION])
        for component, fields in SAFE_FIELDS:
            ctx.ext.schematic.registerSafeFields(component, fields)
