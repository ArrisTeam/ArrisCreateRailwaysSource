# -*- coding: utf-8 -*-

import math

from ..CreateSDK.ClientInteractions import holdsItem
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.TrackCouplersClient import (BASE_ORDER, SHAPE_TO_STATE, _hoverState, _poseStraight, _targetSession,
                                             casingOf, cellEntry)
from ..QuModLibs.Client import clientApi
from ..QuModLibs.Systems.Loader.Client import LoaderSystem
from ..Shared.TrackCouplerEcs import SECONDARY

compFactory = clientApi.GetEngineCompFactory()
TARGET_COMPONENT = "TrackTargetComponent"
CELLS_PRIORITY = 545
CELLS_TICKS = 10
REFRESH_TICKS = 4
PREVIEW = "preview"
PREVIEW_SCALE = 1.0 + 1.0 / 16.0


def registerTrackOverlaysClient(ctx):
    registerSystem("ClientWorld", priority=CELLS_PRIORITY)(RailwaysTrackTargetCells)


def targetOf(entity, name):
    comp = entity.getComponent(name)
    base, offset = entity.blockPos, tuple(comp.targetTrack or ()) if comp is not None else ()
    if base is None or len(offset) != 3 or not any(offset):
        return None
    return tuple(int(base[i]) + int(offset[i]) for i in range(3)), bool(comp.targetDirection)


class RailwaysTrackTargetCells(System):

    requiredComponents = [TARGET_COMPONENT]

    def __init__(self, world):
        super(RailwaysTrackTargetCells, self).__init__(world)
        self._tick = 0
        self._cells = {}

    def crowded(self, pos):
        return self._cells.get(pos, 0) > 1

    def update(self, dt=0):
        self._tick += 1
        if self._tick % CELLS_TICKS != 1:
            return
        cells = {}
        for entity in self._matchedEntities:
            if not entity.active or entity.getComponent(TARGET_COMPONENT).bezierSegment >= 0:
                continue
            for name in (TARGET_COMPONENT, SECONDARY):
                target = targetOf(entity, name)
                if target is not None:
                    cells[target[0]] = cells.get(target[0], 0) + 1
        self._cells = cells


def poseAt(pos, front, crowded=False, shape=None):
    key = "%d,%d,%d" % pos
    entry = cellEntry(key)
    if not entry and shape in SHAPE_TO_STATE:
        base, rotation = SHAPE_TO_STATE[shape]
        entry = [BASE_ORDER.index(base), rotation]
    pose = _poseStraight({key: entry}, pos, front) if entry else None
    if pose is None or not crowded:
        return pose
    (x, y, z), yaw = pose[0], math.radians(pose[1])
    return ((round(x - math.cos(yaw), 4), y, round(z - math.sin(yaw), 4)),) + tuple(pose[1:])


def _molang(overlay):
    (_center, yaw, pitch, roll), index, scale = overlay
    return (("query.mod.toy", yaw), ("query.mod.tox", pitch), ("query.mod.toz", roll), ("query.mod.tos", scale),
            ("query.mod.cpo", index))


def _spawn(entityType, overlay):
    eid = LoaderSystem.getSystem().CreateClientEntityByTypeStr(entityType, overlay[0][0], (0.0, 0.0))
    if not eid:
        return None
    model = compFactory.CreateModel(eid)
    if model:
        model.SetEntityShadowShow(False)
    query = compFactory.CreateQueryVariable(eid)
    if query:
        for name, value in _molang(overlay):
            query.Register(name, 0.0)
            query.Set(name, float(value))
    return eid


def _update(eid, overlay):
    query = compFactory.CreateQueryVariable(eid)
    if query:
        for name, value in _molang(overlay):
            query.Set(name, float(value))


class TrackOverlaySystem(System):

    ENTITY = ""
    POINT_TYPE = ""
    ITEMS = ()
    TARGETS = (TARGET_COMPONENT,)
    PREVIEW_INDEX = 0

    def __init__(self, world):
        super(TrackOverlaySystem, self).__init__(world)
        self._tick = 0
        self._poses = {}
        self._placed = {}
        self._shown = {}

    def indexOf(self, entity):
        raise NotImplementedError

    def shapeOf(self, entity, name):
        return None

    def onDimensionChanged(self, toDimensionId):
        self._show({})
        self._poses, self._placed = {}, {}

    def update(self, dt=0):
        self._tick += 1
        refresh = self._tick % REFRESH_TICKS == 1
        if refresh:
            self._placed = self._collect()
        preview = self._preview()
        if preview is not None:
            self._show(dict(self._placed, **{PREVIEW: preview}))
        elif refresh or PREVIEW in self._shown:
            self._show(self._placed)

    def _collect(self):
        cells = self._world.getSystem("RailwaysTrackTargetCells")
        poses, placed = {}, {}
        for entity in self._matchedEntities:
            index = self.indexOf(entity) if entity.active else None
            if index is None:
                continue
            for name in self.TARGETS:
                target = targetOf(entity, name)
                if target is None:
                    continue
                pos, front = target
                cell = "%d,%d,%d" % pos
                state = (pos, front, cells is not None and cells.crowded(pos), self.shapeOf(entity, name),
                         tuple(cellEntry(cell) or ()), tuple(casingOf(cell) or ()))
                known = self._poses.get((entity.id, name))
                if known is None or known[0] != state:
                    known = (state, poseAt(*state[:4]))
                poses[(entity.id, name)] = known
                if known[1] is not None:
                    placed[(entity.id, name)] = (known[1], index, 1.0)
        self._poses = poses
        return placed

    def _preview(self):
        selection = _targetSession[0] or _hoverState[0]
        if not selection or selection.get("type") != self.POINT_TYPE or selection.get("bezier") \
                or not any(holdsItem(item) for item in self.ITEMS):
            return None
        pose = poseAt(tuple(int(v) for v in selection["pos"]), bool(selection.get("front")))
        return (pose, self.PREVIEW_INDEX, PREVIEW_SCALE) if pose is not None else None

    def _show(self, want):
        for key in list(self._shown):
            eid, shown = self._shown[key]
            if key not in want or want[key][0][0] != shown[0][0]:
                LoaderSystem.getSystem().DestroyClientEntity(eid)
                del self._shown[key]
        for key, overlay in want.items():
            entry = self._shown.get(key)
            if entry is None:
                eid = _spawn(self.ENTITY, overlay)
                if eid:
                    self._shown[key] = [eid, overlay]
            elif entry[1] != overlay:
                _update(entry[0], overlay)
                entry[1] = overlay
