# -*- coding: utf-8 -*-

from . import Palettes

KINDS = (("locometal_end_ladder", True), ("locometal_rung_ladder", False))
MEMBERS = tuple((Palettes.blockOf(kind, color), floating) for kind, floating in KINDS for color in Palettes.COLORS)
BLOCKS = frozenset(name for name, _ in MEMBERS)


def ghostEntity(blockName):
    return "railways:ghost_" + blockName.split(":", 1)[1]


def registerLadders(ctx):
    from ..CreateSDK.Ladders import addLadder
    for name, floating in MEMBERS:
        addLadder(name, floating=floating, ghostEntity=ghostEntity(name))
