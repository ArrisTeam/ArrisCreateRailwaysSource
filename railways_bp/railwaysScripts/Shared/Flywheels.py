# -*- coding: utf-8 -*-

from . import Palettes

KIND = "locometal_flywheel"
MAIN_FLYWHEEL = "create:flywheel"
BLOCKS = frozenset(Palettes.blockOf(KIND, color) for color in Palettes.COLORS)


def isFlywheel(blockName):
    return blockName in BLOCKS


def registerBlocks(ext):
    from ..CreateSDK.KineticConfig import BLOCK_BEHAVIOURS, BLOCK_COMPONENTS
    components, behaviours = BLOCK_COMPONENTS[MAIN_FLYWHEEL], BLOCK_BEHAVIOURS.get(MAIN_FLYWHEEL, [])
    for name in sorted(BLOCKS):
        ext.registerBlock(name, components=list(components), behaviours=list(behaviours))
