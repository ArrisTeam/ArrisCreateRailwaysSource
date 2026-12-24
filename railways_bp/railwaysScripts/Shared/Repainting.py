# -*- coding: utf-8 -*-

import copy

from . import Doors, HingedDoors, PaintPitchers, Palettes, Trapdoors
from .Paint import PAINT, colorName

BRUSH = "railways:paint_brush"
SANDPAPER_TAG = "create:sand_paper"
DRINK_BLOCKERS = frozenset((BRUSH, "create:potato_cannon"))


def opensFirst(blockName):
    return Doors.isDoor(blockName) or HingedDoors.isDoor(blockName) or Trapdoors.isTrapdoor(blockName)


def _name(item):
    return (item or {}).get("newItemName") or ""


def brushTarget(blockName, offhandItem):
    fluid = PaintPitchers.fluidOf(_name(offhandItem))
    if fluid is None or fluid[0] != PAINT:
        return None
    color = colorName(fluid[1])
    return Palettes.paintedName(blockName, color) if color else None


def sandTarget(blockName):
    return Palettes.paintedName(blockName, Palettes.NETHERITE)


def spentPitcher(offhandItem):
    fluid = PaintPitchers.fluidOf(_name(offhandItem))
    if fluid is None:
        return None
    levels = PaintPitchers.levelsOf(offhandItem) - 1
    return PaintPitchers.write(copy.deepcopy(offhandItem), fluid[0], levels * PaintPitchers.FLUID_PER_LEVEL, fluid[1])


def blocksDrinking(mainItem, offhandItem):
    return PaintPitchers.fluidOf(_name(mainItem)) is not None and _name(offhandItem) in DRINK_BLOCKERS
