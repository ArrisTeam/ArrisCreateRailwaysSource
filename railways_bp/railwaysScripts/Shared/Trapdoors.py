# -*- coding: utf-8 -*-

from . import Palettes

KIND = "locometal_trapdoor"
STATE_WINDOWED = "railways:windowed"
BLOCKS = frozenset(Palettes.blockOf(KIND, color) for color in Palettes.COLORS)
WRENCH = "create:wrench"


def isTrapdoor(blockName):
    return blockName in BLOCKS


def wrenched(states):
    out = dict(states)
    out[STATE_WINDOWED] = not bool(states.get(STATE_WINDOWED))
    return out


def registerTrapdoors(ctx):
    from ..CreateSDK.Trapdoors import addTrapdoor
    for name in sorted(BLOCKS):
        addTrapdoor(name)
