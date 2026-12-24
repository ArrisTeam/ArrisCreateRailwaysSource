# -*- coding: utf-8 -*-

from ..CreateSDK.DeployerRules import registerBlockMaterial, registerRule
from ..CreateSDK.Placements import RotatedPillarKineticPlacement
from ..Shared import Flywheels


def registerFlywheels(ctx):
    Flywheels.registerBlocks(ctx.ext)
    for name in sorted(Flywheels.BLOCKS):
        type("RailwaysFlywheelPlacement_" + name.split(":", 1)[1], (RotatedPillarKineticPlacement,), {"BLOCK_ID": name})
        if registerRule:
            registerRule(name)
            registerBlockMaterial(name, "netherite")
