# -*- coding: utf-8 -*-

NAME = "替换列车轨道"
ICON = "textures/railways/gui/roller_modes/track_replace"


def trackPosition(pos, profile):
    x, y, z = int(pos[0]), int(pos[1]), int(pos[2])
    if profile is not None and (x, z) in profile:
        return x, int(profile[(x, z)]) + 1, z
    return x, y + 1, z


def needsBlockSwap(blockName, pieces, newBlock, material):
    return blockName != newBlock or any(piece != material for piece in (pieces or ()))
