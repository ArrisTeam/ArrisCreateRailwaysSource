# -*- coding: utf-8 -*-

from ..CreateSDK.TrackMaterialFamily import isTrackBlock
from ..QuModLibs.Server import levelId, serverApi

compFactory = serverApi.GetEngineCompFactory()
AIR = "minecraft:air"
SLOW_TICKS = 20
OFFSETS = ((0, 1, 0), (0, -1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))
_CIRCUIT_WORDS = ("redstone", "repeater", "comparator")
_CIRCUIT_SUFFIXES = ("_button", "_pressure_plate", "lever", "observer", "tripwire_hook", "detector_rail", "trapped_chest",
                     "target", "lectern", "sculk_sensor", "daylight_detector", "daylight_detector_inverted", "lightning_rod")


def _strength(redstone, cell, dimensionId):
    strength = redstone.GetStrength(cell, dimensionId)
    return -1 if strength is None else int(strength)


def _isCircuit(redstone, cell, dimensionId, name):
    if name.startswith("minecraft:"):
        return name.endswith(_CIRCUIT_SUFFIXES) or any(word in name for word in _CIRCUIT_WORDS)
    return not isTrackBlock(name) and _strength(redstone, cell, dimensionId) >= 0


def _nearCircuit(redstone, blockInfo, cell, pos, dimensionId):
    for dx, dy, dz in OFFSETS:
        beside = (cell[0] + dx, cell[1] + dy, cell[2] + dz)
        if beside == tuple(pos):
            continue
        name = (blockInfo.GetBlockNew(beside, dimensionId) or {}).get("name") or AIR
        if name != AIR and _isCircuit(redstone, beside, dimensionId, name):
            return True
    return False


class NeighborPower(object):

    def __init__(self):
        self._sides = {}

    def read(self, entityId, pos, dimensionId, recheck):
        redstone = compFactory.CreateRedStone(levelId)
        blockInfo = compFactory.CreateBlockInfo(levelId)
        sides = self._sides.setdefault(entityId, [None] * len(OFFSETS))
        out = []
        for side, (dx, dy, dz) in enumerate(OFFSETS):
            neighbor = (pos[0] + dx, pos[1] + dy, pos[2] + dz)
            name = (blockInfo.GetBlockNew(neighbor, dimensionId) or {}).get("name") or AIR
            if name == AIR or isTrackBlock(name) or (not recheck and sides[side] == (name, False)):
                out.append(False)
                continue
            strength = _strength(redstone, neighbor, dimensionId)
            if recheck or sides[side] != (name, True):
                sides[side] = (name, strength >= 0 or _nearCircuit(redstone, blockInfo, neighbor, pos, dimensionId))
            out.append(strength > 0)
        return out

    def forget(self, entityId):
        self._sides.pop(entityId, None)
