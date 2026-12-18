# -*- coding: utf-8 -*-

from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.TrackCouplersClient import BASE_ORDER, SHAPE_TO_STATE, _poseStraight
from ..CreateSDK.TrackTargets import TARGETING_ITEMS
from ..QuModLibs.Client import clientApi
from ..QuModLibs.Systems.Loader.Client import LoaderSystem
from ..Shared import ClientSettings, TrackCouplers
from ..Shared.TrackCouplerEcs import COMPONENT, SECONDARY, registerBlocks, registerValueBoxes
from . import Settings

compFactory = clientApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 547
OVERLAY_ENTITY = "railways:coupler_overlay"
TARGET_COMPONENT = "TrackTargetComponent"
_VARS = ("query.mod.tot", "query.mod.tos", "query.mod.toy", "query.mod.tox", "query.mod.toz", "query.mod.cpo")


def registerTrackCouplersClient(ctx):
    registerBlocks(ctx.ext)
    registerValueBoxes(ctx.ext)
    TARGETING_ITEMS[TrackCouplers.BLOCK] = TrackCouplers.POINT_TYPE
    registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysTrackCouplerOverlaySystem)
    if ctx.hasCapability("goggle_info_providers"):
        ctx.ext.goggles.registerProvider(TrackCouplers.BLOCK, _goggles)


def _goggles(ctx):
    entity = ctx["entity"]
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    if not ctx["wearingGoggles"] or comp is None:
        return None
    text = TrackCouplers.trainName
    problem = text(comp.problem) if Settings.isEnabled(ClientSettings.COUPLER_DEBUG) else ""
    return {"rows": TrackCouplers.goggleRows(text(comp.mode), text(comp.train1), text(comp.train2), text(comp.operation),
                                             text(comp.error), problem)}


def poseOf(base, target, front, shape):
    state = SHAPE_TO_STATE.get(shape) if shape else None
    if state is None or len(target or ()) != 3:
        return None
    pos = (int(base[0] + target[0]), int(base[1] + target[1]), int(base[2] + target[2]))
    table = {"%d,%d,%d" % pos: [BASE_ORDER.index(state[0]), state[1]]}
    return _poseStraight(table, pos, bool(front))


def inputsOf(entity):
    comp = entity.getComponent(COMPONENT)
    base = entity.blockPos
    if comp is None or base is None:
        return None
    points = []
    for name, shape in ((TARGET_COMPONENT, comp.shape1), (SECONDARY, comp.shape2)):
        target = entity.getComponent(name)
        track = tuple(int(v) for v in (target.targetTrack or ())) if target is not None else ()
        points.append((track, bool(target.targetDirection) if target is not None else True,
                       TrackCouplers.trainName(shape)))
    return tuple(int(v) for v in base), bool(comp.pointsOk), TrackCouplers.trainName(comp.mode), tuple(points)


def wanted(entityId, inputs):
    base, ok, mode, points = inputs
    overlay = TrackCouplers.overlayIndex(ok, mode)
    out = {}
    for which, (track, front, shape) in enumerate(points):
        if len(track) != 3 or not any(track):
            continue
        pose = poseOf(base, track, front, shape)
        if pose is not None:
            out[(entityId, which)] = (pose, overlay)
    return out


def _spawn(pose, overlay):
    eid = LoaderSystem.getSystem().CreateClientEntityByTypeStr(OVERLAY_ENTITY, pose[0], (0.0, 0.0))
    if not eid:
        return None
    model = compFactory.CreateModel(eid)
    if model:
        model.SetEntityShadowShow(False)
    query = compFactory.CreateQueryVariable(eid)
    if query:
        for name in _VARS:
            query.Register(name, 0.0)
        _push(query, pose, overlay)
    return eid


def _push(query, pose, overlay):
    query.Set("query.mod.tot", 0.0)
    query.Set("query.mod.tos", 1.0)
    query.Set("query.mod.toy", float(pose[1]))
    query.Set("query.mod.tox", float(pose[2]))
    query.Set("query.mod.toz", float(pose[3]))
    query.Set("query.mod.cpo", float(overlay))


class RailwaysTrackCouplerOverlaySystem(System):
    requiredComponents = [COMPONENT, TARGET_COMPONENT, SECONDARY]

    def __init__(self, world):
        super(RailwaysTrackCouplerOverlaySystem, self).__init__(world)
        self._overlays = {}
        self._cache = {}

    def onDimensionChanged(self, toDimensionId):
        for entry in self._overlays.values():
            LoaderSystem.getSystem().DestroyClientEntity(entry["eid"])
        self._overlays = {}
        self._cache = {}

    def update(self, dt=0):
        want = {}
        cache = {}
        for entity in self._matchedEntities:
            inputs = inputsOf(entity) if entity.active else None
            if inputs is None:
                continue
            cached = self._cache.get(entity.id)
            if cached is None or cached[0] != inputs:
                cached = (inputs, wanted(entity.id, inputs))
            cache[entity.id] = cached
            want.update(cached[1])
        self._cache = cache
        if want or self._overlays:
            self._apply(want)

    def _apply(self, want):
        system = LoaderSystem.getSystem()
        for key in list(self._overlays):
            entry = self._overlays[key]
            if want.get(key) is None or want[key][0][0] != entry["want"][0][0]:
                system.DestroyClientEntity(self._overlays.pop(key)["eid"])
        for key, value in want.items():
            entry = self._overlays.get(key)
            if entry is None:
                eid = _spawn(value[0], value[1])
                if eid:
                    self._overlays[key] = {"eid": eid, "want": value}
            elif entry["want"] != value:
                query = compFactory.CreateQueryVariable(entry["eid"])
                if query:
                    _push(query, value[0], value[1])
                entry["want"] = value
