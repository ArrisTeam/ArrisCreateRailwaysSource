# -*- coding: utf-8 -*-

from ..CreateSDK.TrackMaterialFamily import isTrackBlock
from ..QuModLibs.Server import levelId, serverApi
from . import NeighborSignal
from .ChunkWarmup import dark
from .EventListen import listenServerEvent
from .NeighborSignal import OFFSETS, neighbor, powered, strengthAt, switched

compFactory = serverApi.GetEngineCompFactory()
AIR = "minecraft:air"
SLOW_TICKS = 20
SETTLE_TICKS = 20
ALL_SIDES = 63
NOTES = 16
_CIRCUIT_WORDS = ("redstone", "repeater", "comparator")
_CIRCUIT_SUFFIXES = ("_button", "_pressure_plate", "lever", "observer", "tripwire_hook", "detector_rail", "trapped_chest",
                     "target", "lectern", "sculk_sensor", "daylight_detector", "daylight_detector_inverted", "lightning_rod")
_BY_HAND = ("lever", "_button", "_pressure_plate")
_readers = {}


def _nameAt(cell, dimensionId):
    return (compFactory.CreateBlockInfo(levelId).GetBlockNew(cell, dimensionId) or {}).get("name") or AIR


def _isCircuit(cell, dimensionId, name):
    if name.startswith("minecraft:"):
        return name.endswith(_CIRCUIT_SUFFIXES) or any(word in name for word in _CIRCUIT_WORDS)
    return not isTrackBlock(name) and strengthAt(cell, dimensionId) >= 0


def _nearCircuit(cell, pos, dimensionId):
    for side in range(len(OFFSETS)):
        beside = neighbor(cell, side)
        if beside == pos:
            continue
        name = _nameAt(beside, dimensionId)
        if name != AIR and _isCircuit(beside, dimensionId, name):
            return True
    return False


def _onNeighborChanged(args):
    reader = _readers.get(args.get("blockName"))
    if reader is not None:
        reader.changed((int(args["posX"]), int(args["posY"]), int(args["posZ"])), int(args.get("dimensionId", 0) or 0), switched(args))


def _byHand(cell, dimensionId):
    name = _nameAt(cell, dimensionId)
    return name.startswith("minecraft:") and name.endswith(_BY_HAND) and strengthAt(cell, dimensionId) >= 0


def unsure(pos, dimensionId, sides, settling):
    if settling:
        return sides
    held = 0
    for side in range(len(OFFSETS)):
        if sides >> side & 1 and dark(pos, dimensionId, side) and not _byHand(neighbor(pos, side), dimensionId):
            held |= 1 << side
    return held


class NeighborPower(object):

    def __init__(self):
        self._sides = {}
        self._noted = {}
        self._owners = {}
        self._places = {}

    def connect(self, ctx, blocks):
        NeighborSignal.connect(ctx)
        if not _readers:
            listenServerEvent("BlockNeighborChangedServerEvent", _onNeighborChanged)
        for block in blocks:
            _readers[block] = self

    def read(self, entityId, pos, dimensionId, recheck):
        sides = None if recheck else self._sides.get(entityId)
        if sides is None:
            return self._recheck(entityId, pos, dimensionId)
        lit = 0
        for side in sides:
            if powered(pos, dimensionId, side):
                lit |= 1 << side
        return lit

    def noted(self, entityId):
        return self._noted.pop(entityId, ())

    def changed(self, pos, dimensionId, itself):
        entityId = self._owners.get((dimensionId, pos))
        if not itself:
            self._sides.pop(entityId, None)
        elif entityId in self._sides:
            notes = self._noted.setdefault(entityId, [])
            if len(notes) < NOTES:
                notes.append(self.read(entityId, pos, dimensionId, False))

    def forget(self, entityId):
        self._sides.pop(entityId, None)
        self._noted.pop(entityId, None)
        self._owners.pop(self._places.pop(entityId, None), None)

    def _recheck(self, entityId, pos, dimensionId):
        sides, lit = [], 0
        for side in range(len(OFFSETS)):
            cell = neighbor(pos, side)
            name = _nameAt(cell, dimensionId)
            if name == AIR or isTrackBlock(name):
                continue
            strength = strengthAt(cell, dimensionId)
            on = (strength > 0 or not name.startswith("minecraft:")) and powered(pos, dimensionId, side)
            if on or strength >= 0 or _nearCircuit(cell, pos, dimensionId):
                sides.append(side)
            if on:
                lit |= 1 << side
        self._sides[entityId] = sides
        self._places[entityId] = place = (dimensionId, tuple(pos))
        self._owners[place] = entityId
        return lit
