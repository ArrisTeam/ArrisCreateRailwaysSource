# -*- coding: utf-8 -*-

import math

from ..CreateSDK.ClientInteractions import holdsItem
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.TrackCouplersClient import (AXES, BASE_ORDER, STATE_BASE, STATE_ROT, cellEntry, curveRecord, decodeShape,
                                             getNormal)
from ..QuModLibs.Client import clientApi, levelId
from ..Shared import TrackBuffers
from ..Shared.TrackCouplerEcs import SECONDARY
from .TrackOverlays import TARGET_COMPONENT, targetOf

compFactory = clientApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 548
WRENCH = "create:wrench"
HOLD_TICKS = 4
SCAN_TICKS = 10
SPRING_GREEN = (0.0, 1.0, 187 / 255.0)
GREEN = (0.0, 1.0, 0.0)
LINE_WIDTH = 1.0 / 16
INFLATE = 1.0 / 32
TRACK_BOX_HEIGHT = 6.0 / 16
MAX_BLOCKS = 8


def registerEdgePointHighlighter(ctx):
    registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysEdgePointHighlighter)


def _add(a, b, scale=1.0):
    return tuple(a[i] + b[i] * scale for i in range(3))


def _cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _unit(v):
    length = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / length for c in v)


def curveOf(entity, comp, cell):
    if comp.bezierSegment < 0 or len(comp.bezierTarget or ()) != 3:
        return None
    return "|".join(sorted("%d,%d,%d" % tuple(int(v) for v in end) for end in (cell, _add(entity.blockPos, comp.bezierTarget))))


def curvePoint(world, key, segment):
    record, system = curveRecord(key), world.getSystem("TrackOutlineSystem")
    cached = system._cachedSegments(key, record) if record and system is not None else None
    return cached["segs"][segment] if cached is not None and 0 <= segment < len(cached["segs"]) else None


def pointOf(world, entity, name):
    target = targetOf(entity, name)
    if target is None:
        return None
    cell, front = target
    step = -1.0 if front else 1.0
    comp = entity.getComponent(name)
    curve = curveOf(entity, comp, cell)
    if curve is not None:
        found = curvePoint(world, curve, comp.bezierSegment)
        if found is None:
            return cell, None, None
        return tuple(int(math.floor(v)) for v in found[0]), tuple(v * step for v in found[1]), found[2]
    entry = cellEntry("%d,%d,%d" % cell)
    shape = decodeShape({STATE_BASE: BASE_ORDER[int(entry[0])], STATE_ROT: int(entry[1])}) if entry else None
    if shape is None:
        return cell, None, None
    return cell, tuple(v * step for v in _unit(AXES[shape][0])), getNormal(shape)


def _trackBox(cell):
    lo = tuple(float(v) for v in cell)
    return lo, (lo[0] + 1.0, lo[1] + TRACK_BOX_HEIGHT, lo[2] + 1.0), (lo[0] + 0.5, lo[1] + TRACK_BOX_HEIGHT / 2, lo[2] + 0.5)


def arrow(block, spot, forward, normal, onTrack):
    side = _unit(_cross(forward, normal))
    if onTrack:
        center = (block[0] + 0.5, block[1] + 0.5 + 0.625, block[2] + 0.5)
        back = _add(center, forward, -0.3)
        return _add(center, forward, 0.95), _add(back, side, 1.25), _add(back, side, -1.25)
    center = (spot[0], spot[1] + 0.125, spot[2])
    return _add(center, forward, 0.45), _add(center, side, 0.45), _add(center, side, -0.45)


def outlines(block, first, second, signal, onTrack):
    lo, hi, spot = _trackBox(first[0])
    boxes = [("block", tuple(v - INFLATE for v in block), tuple(v + 1 + INFLATE for v in block), SPRING_GREEN),
             ("track", lo, hi, SPRING_GREEN)]
    lines = [("connector", tuple(v + 0.5 for v in block), spot, SPRING_GREEN)]
    if signal and first[1] is not None:
        tip, left, right = arrow(block, spot, first[1], first[2], onTrack)
        lines += [("arrow_a", tip, left, SPRING_GREEN), ("arrow_b", tip, right, SPRING_GREEN)]
    if second is not None:
        lo, hi, other = _trackBox(second[0])
        boxes.append(("track2", lo, hi, GREEN))
        lines.append(("connector2", spot, other, GREEN))
    return boxes, lines


class RailwaysEdgePointHighlighter(System):
    requiredComponents = [TARGET_COMPONENT]

    def __init__(self, world):
        super(RailwaysEdgePointHighlighter, self).__init__(world)
        self._tick = 0
        self._holding = False
        self._aimed = None
        self._until = 0
        self._found = []

    def update(self, dt=0):
        self._tick += 1
        if self._tick % HOLD_TICKS == 1:
            self._holding = holdsItem(WRENCH)
        outline = self._world.getSystem("OutlineSystem") if self._holding else None
        if outline is None:
            return
        aim = self._aim()
        if aim != self._aimed or self._tick >= self._until:
            self._aimed, self._until, self._found = aim, self._tick + SCAN_TICKS, self._find(*aim)
        for index, (boxes, lines) in enumerate(self._found):
            for name, lo, hi, color in boxes:
                outline.showAabbOutline("railways_edge_%d_%s" % (index, name), lo, hi, color, LINE_WIDTH)
            for name, start, end, color in lines:
                outline.showSegment("railways_edge_%d_%s" % (index, name), start, end, color)

    def _aim(self):
        pick = compFactory.CreateCamera(levelId).PickFacing() or {}
        pos = (int(pick["x"]), int(pick["y"]), int(pick["z"])) if pick.get("type") == "Block" else None
        system = self._world.getSystem("TrackOutlineSystem")
        if system is None or system.selectedCurveKey is None:
            return pos, None, -1
        return pos, system.selectedCurveKey, system.selectedSegmentIndex

    def _find(self, pos, curve, segment):
        hosts = [entity for entity in self._matchedEntities if entity.active and entity.blockPos is not None
                 and entity.getComponent(TARGET_COMPONENT).pointType != TrackBuffers.POINT_TYPE]
        for entity in hosts:
            if pos == tuple(int(v) for v in entity.blockPos):
                return self._outlines([entity], False)
        found = []
        if pos is not None and cellEntry("%d,%d,%d" % pos):
            found = [entity for entity in hosts if self._onCell(entity, pos)]
        elif curve is not None:
            found = [entity for entity in hosts if self._onCurve(entity, curve, segment)]
        return self._outlines(found[:MAX_BLOCKS], True)

    @staticmethod
    def _onCell(entity, pos):
        for name in (TARGET_COMPONENT, SECONDARY):
            target = targetOf(entity, name)
            if target is not None and target[0] == pos and entity.getComponent(name).bezierSegment < 0:
                return True
        return False

    @staticmethod
    def _onCurve(entity, curve, segment):
        comp, target = entity.getComponent(TARGET_COMPONENT), targetOf(entity, TARGET_COMPONENT)
        return target is not None and curveOf(entity, comp, target[0]) == curve and abs(comp.bezierSegment - segment) <= 1

    def _outlines(self, entities, onTrack):
        out = []
        for entity in entities:
            first = pointOf(self._world, entity, TARGET_COMPONENT)
            if first is not None:
                out.append(outlines(tuple(int(v) for v in entity.blockPos), first, pointOf(self._world, entity, SECONDARY),
                                    entity.getComponent("SignalComponent") is not None, onTrack))
        return out
