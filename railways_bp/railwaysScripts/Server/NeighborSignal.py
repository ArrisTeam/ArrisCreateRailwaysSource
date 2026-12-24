# -*- coding: utf-8 -*-

from ..CreateSDK.ServerRedstone import circuitInput
from ..QuModLibs.Server import levelId, serverApi

compFactory = serverApi.GetEngineCompFactory()
OFFSETS = ((0, 1, 0), (0, -1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))
FACES = ("up", "down", "north", "south", "west", "east")
_ON_WORDS, _OFF_WORDS = ("powered", "lit"), ("unpowered", "unlit")
_inputFrom = [None]
_seesShape = [False]


def connect(ctx):
    if circuitInput:
        _inputFrom[0], _seesShape[0] = circuitInput, True
        return
    read = ctx.ext.redstone.inputFrom if ctx.hasCapability("redstone_signals") else None
    _seesShape[0] = read is not None and ctx.hasCapability("redstone_wire_shape")
    _inputFrom[0] = (lambda pos, dimensionId, face: read(pos, dimensionId, face, wireShape=True)) if _seesShape[0] else read


def seesWireShape():
    return _seesShape[0]


def neighbor(pos, side):
    return pos[0] + OFFSETS[side][0], pos[1] + OFFSETS[side][1], pos[2] + OFFSETS[side][2]


def strengthAt(cell, dimensionId):
    strength = compFactory.CreateRedStone(levelId).GetStrength(cell, dimensionId)
    return -1 if strength is None else int(strength)


def powered(pos, dimensionId, side):
    if _inputFrom[0] is not None:
        return _inputFrom[0](pos, dimensionId, FACES[side]) > 0
    return strengthAt(neighbor(pos, side), dimensionId) > 0


def hasSignal(pos, dimensionId):
    return any(powered(pos, dimensionId, side) for side in range(len(OFFSETS)))


def switched(args):
    before, after = args.get("fromBlockName") or "", args.get("toBlockName") or ""
    if before == after:
        return bool(after) and not (after.startswith("minecraft:") and any(word in _ON_WORDS for word in _words(after)))
    return before.partition(":")[0] == after.partition(":")[0] and _element(before) == _element(after)


def _words(name):
    return name.partition(":")[2].split("_")


def _element(name):
    return [word for word in _words(name) if word not in _ON_WORDS + _OFF_WORDS]
