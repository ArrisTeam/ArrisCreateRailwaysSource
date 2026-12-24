# -*- coding: utf-8 -*-

import math

from .Buffers import PLANKS, PLANKS_ITEMS
from .Semaphores import facingBoneYaw
from .SmokeStacks import DYE_COLORS, DYES
from .Tracks import MONORAIL_TRACK, NARROW_GAUGE, WIDE_GAUGE

STANDARD = "railways:buffer"
NARROW = "railways:buffer_narrow"
WIDE = "railways:buffer_wide"
MONO = "railways:buffer_mono"
BLOCKS = (STANDARD, NARROW, WIDE, MONO)
POINT_TYPE = "railways:buffer"
STATE_FACING = "minecraft:cardinal_direction"
STYLES = {
    STANDARD: (("standard", "buffer_stop"), ("short", "buffer_stop_short_support")),
    NARROW: (("standard", "narrow_buffer_stop"), ("mono", "narrow_mono_buffer_stop")),
    WIDE: (("standard", "wide_buffer_stop"),),
    MONO: (("standard", "monorail_buffer_stop"), ("mono", "monorail_mono_buffer_stop"), ("side", "monorail_side_buffer_stop")),
}
MONO_SIDE_STYLE = 2
WOOD_VARIANT = frozenset((STANDARD, NARROW, MONO))
HANGING = frozenset((MONO,))
OK_SHAPES = frozenset(("zo", "xo", "pd", "nd", "tn", "ts", "te", "tw"))
_BIAS = 10.0
_FACE_AXIS = {0: "y", 1: "y", 2: "z", 3: "z", 4: "x", 5: "x"}
FACE_OFFSET = {0: (0, -1, 0), 1: (0, 1, 0), 2: (0, 0, -1), 3: (0, 0, 1), 4: (-1, 0, 0), 5: (1, 0, 0)}
_FACING_AXIS = {"north": "z", "south": "z", "west": "x", "east": "x"}
_OPPOSITE = {"north": "south", "south": "north", "west": "east", "east": "west"}
TEXTS = {
    "buffer.invalid_shape": "挡车器只能放置在笔直的轨道上",
}


def mountedEntityOf(block):
    return block + "_mounted"


def blockForTrack(trackType):
    return {NARROW_GAUGE: NARROW, WIDE_GAUGE: WIDE, MONORAIL_TRACK: MONO}.get(trackType, STANDARD)


def monoPlacement(face):
    if face == 0:
        return (0, -1, 0), True, 0
    if face == 1:
        return (0, 1, 0), False, 0
    return (0, 1, 0), False, MONO_SIDE_STYLE


def placement(axis, positive):
    cos, sin = math.cos(_BIAS), math.sin(_BIAS)
    x = axis[0] * cos + axis[2] * sin
    z = axis[2] * cos - axis[0] * sin
    if abs(x) > abs(z):
        facing = "east" if positive else "west"
    else:
        facing = "south" if positive else "north"
    return facing, not positive


def wrenchChange(block, facing, style, face):
    if _FACE_AXIS.get(face) == _FACING_AXIS.get(facing):
        return "style", (int(style) + 1) % len(STYLES[block])
    return "facing", _OPPOSITE.get(facing, "north")


def useChange(block, itemName, planks, color):
    if block not in STYLES:
        return None
    wood = PLANKS_ITEMS.get(itemName) if block in WOOD_VARIANT else None
    if wood is not None and PLANKS.index(wood) != planks:
        return {"planks": PLANKS.index(wood)}
    dye = DYES.get(itemName)
    if dye is None or dye == color:
        return None
    return {"color": dye}


def claimsUse(block, itemName):
    return block in STYLES and (itemName in DYES or (block in WOOD_VARIANT and itemName in PLANKS_ITEMS))


def effectBlockOf(change):
    if "planks" in change:
        return "minecraft:%s_planks" % PLANKS[change["planks"]]
    return "minecraft:%s_wool" % DYE_COLORS[change["color"]]
