# -*- coding: utf-8 -*-

import math

JE_GUI_BLOCKS = ("minecraft:cartography_table", "minecraft:crafting_table", "minecraft:grindstone", "minecraft:loom",
                 "minecraft:smithing_table", "minecraft:stonecutter")
BEDROCK_NAMES = {"minecraft:stonecutter": "minecraft:stonecutter_block"}
SCREEN_BLOCKS = tuple(BEDROCK_NAMES.get(name, name) for name in JE_GUI_BLOCKS) + ("minecraft:stonecutter",)
WORKBENCH_BLOCKS = ("minecraft:crafting_table",)
REACH_SQ = 64.0


def blocksFor(vanillaScreens):
    return SCREEN_BLOCKS if vanillaScreens else WORKBENCH_BLOCKS


def withinReach(foot, center):
    return sum((float(foot[i]) - (math.floor(center[i]) + 0.5)) ** 2 for i in range(3)) <= REACH_SQ
