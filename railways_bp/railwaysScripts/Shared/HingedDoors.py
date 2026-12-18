# -*- coding: utf-8 -*-

from . import Palettes

STYLE = "hinged_locometal_door"
BLOCKS = frozenset(Palettes.blockOf(STYLE, color) for color in Palettes.COLORS)

STATE_FACING = "minecraft:cardinal_direction"
STATE_UPPER = "railways:upper"
STATE_OPEN = "railways:open"
STATE_HINGE = "railways:hinge"
STATE_POWERED = "railways:powered"
STATE_WINDOWED = "railways:windowed"
HINGE_LEFT, HINGE_RIGHT = "left", "right"
FACINGS = ("north", "south", "west", "east")
WRENCH = "create:wrench"
SOUND_OPEN = "open.iron_door"
SOUND_CLOSE = "close.iron_door"

_Y_ROT = {"south": 0, "west": 90, "north": 180, "east": 270}
PLATES = {
    "south": ((0, 0, 0), (16, 16, 3)),
    "north": ((0, 0, 13), (16, 16, 16)),
    "west": ((13, 0, 0), (16, 16, 16)),
    "east": ((0, 0, 0), (3, 16, 16)),
}
_OPEN_PLATES = {"east": ("north", "south"), "south": ("east", "west"), "west": ("south", "north"),
                "north": ("west", "east")}


def isDoor(blockName):
    return blockName in BLOCKS


def isUpper(states):
    return bool((states or {}).get(STATE_UPPER))


def isOpen(states):
    return bool((states or {}).get(STATE_OPEN))


def otherHalf(pos, states):
    return (pos[0], pos[1] + (-1 if isUpper(states) else 1), pos[2])


def lowerPos(pos, states):
    return (pos[0], pos[1] - 1, pos[2]) if isUpper(states) else tuple(pos)


def plateOf(facing, opened, hinge):
    if not opened:
        return facing
    right, left = _OPEN_PLATES[facing]
    return right if hinge == HINGE_RIGHT else left


def modelOf(upper, opened, hinge):
    side = "right" if (hinge == HINGE_RIGHT) != bool(opened) else "left"
    return ("top" if upper else "bottom", side)


def jeYRot(facing, opened, hinge):
    yRot = _Y_ROT[facing] + 90
    if opened:
        yRot += 90
        if hinge == HINGE_RIGHT:
            yRot += 180
    return yRot % 360


def poweredPatch(states, powered):
    powered = bool(powered)
    if powered == bool((states or {}).get(STATE_POWERED)):
        return None
    return {STATE_POWERED: powered, STATE_OPEN: powered}


def paintTarget(pos, blockName, states):
    if blockName not in BLOCKS:
        return None
    lower = lowerPos(pos, states)
    return lower, (lower[0], lower[1] + 1, lower[2])
