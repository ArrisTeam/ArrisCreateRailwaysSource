# -*- coding: utf-8 -*-

from ..CreateSDK.Placements import RotatedPillarKineticPlacement
from ..Shared import Flywheels


def registerFlywheels(ctx):
    Flywheels.registerBlocks(ctx.ext)
    for name in sorted(Flywheels.BLOCKS):
        type("RailwaysFlywheelPlacement_" + name.split(":", 1)[1], (RotatedPillarKineticPlacement,), {"BLOCK_ID": name})
