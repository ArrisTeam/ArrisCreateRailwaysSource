# -*- coding: utf-8 -*-

import uuid

from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.Handcars import hasTag
from ..CreateSDK.ServerWorldAccess import ServerWorld
from ..CreateSDK.TrackCouplers import (AXES, EMPTY, MANAGER, DisplaySource, EdgePointType, SingleBlockEntityEdgePoint,
                                       _TrackTargetPlacement, addCoexistingType, addOccupiedType, addStraightOnlyType,
                                       combineTrains, createEdgePoint, findPoint, forget, getShapeAt, globalTargetPos,
                                       locate, notifyTrains, splitTrain, text, toText)
from ..CreateSDK.TrackTargets import TARGETING_ITEMS
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Handcars, TrackCouplers
from ..Shared.TrackCouplerEcs import COMPONENT, SECONDARY, registerBlocks, registerValueBoxes
from .Configs import option

compFactory = serverApi.GetEngineCompFactory()
WRENCH = "create:wrench"
TARGET_COMPONENT = "TrackTargetComponent"
SYSTEM_PRIORITY = 41
LAZY_TICKS = 10
OK_EVERY = 6
REDSTONE_TICKS = 2
AIR = "minecraft:air"
_OFFSETS = ((0, 1, 0), (0, -1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))


class RailwaysTrackCoupler(SingleBlockEntityEdgePoint):

    def __init__(self):
        super(RailwaysTrackCoupler, self).__init__()
        self.activated = 0
        self.currentTrain = None
        self.secondary = False

    def tick(self, graph, preTrains):
        super(RailwaysTrackCoupler, self).tick(graph, preTrains)
        if self.activated > 0:
            self.activated -= 1
        if self.activated <= 0:
            self.currentTrain = None

    def isActivated(self):
        return self.activated > 0

    def keepAlive(self, train):
        if hasTag(train, Handcars.TAG):
            return
        self.activated = TrackCouplers.ACTIVATED_TICKS
        self.currentTrain = train.id

    def blockEntityAdded(self, entity, front):
        super(RailwaysTrackCoupler, self).blockEntityAdded(entity, front)
        self._notifyTrains()

    def _notifyTrains(self):
        if self.edgeLocation is None:
            return
        graph = MANAGER.getGraph(self.edgeLocation[0])
        if graph is None:
            return
        edge = graph.getConnection(graph.locateNode(self.edgeLocation[0]), graph.locateNode(self.edgeLocation[1]))
        notifyTrains(graph, edge)

    def invalidate(self, level):
        if not self.secondary:
            super(RailwaysTrackCoupler, self).invalidate(level)

    def toDict(self):
        data = super(RailwaysTrackCoupler, self).toDict()
        data["activated"] = int(self.activated)
        if self.currentTrain is not None:
            data["train"] = self.currentTrain
        if self.secondary:
            data["secondary"] = True
        return data

    def readDict(self, data, migration=False):
        super(RailwaysTrackCoupler, self).readDict(data, migration)
        self.activated = int(data.get("activated", 0) or 0)
        self.currentTrain = data.get("train")
        if not migration:
            self.secondary = bool(data.get("secondary", False))


def _primaryOf(entity):
    system = ServerWorld().getSystem("TrackTargetSystem")
    point = system.edgePointOf(entity) if system is not None else None
    return point if isinstance(point, RailwaysTrackCoupler) else None


def _secondaryOf(entity):
    comp = entity.getComponent(SECONDARY)
    if comp is None or not comp.pointId:
        return None
    point = findPoint(MANAGER, TrackCouplers.POINT_TYPE, comp.pointId)
    return point if isinstance(point, RailwaysTrackCoupler) else None


def _shapeAt(entity, comp):
    if len(comp.targetTrack or ()) != 3 or not any(comp.targetTrack):
        return None
    return getShapeAt(entity.dimensionId, globalTargetPos(entity, comp))


def desiredSecondary(entity):
    primary = entity.getComponent(TARGET_COMPONENT)
    comp = entity.getComponent(COMPONENT)
    shape = _shapeAt(entity, primary) if primary is not None else None
    axes = AXES.get(shape) if shape else None
    if not axes or comp is None:
        return None
    offset, effective = TrackCouplers.secondaryOffset(axes[0], int(comp.spacing), bool(primary.targetDirection))
    target = [int(primary.targetTrack[i]) + offset[i] for i in range(3)]
    base = entity.blockPos
    if getShapeAt(entity.dimensionId, (base[0] + target[0], base[1] + target[1], base[2] + target[2])) != shape:
        return None
    return target, effective


def updateSecondary(entity):
    secondary = entity.getComponent(SECONDARY)
    primary = entity.getComponent(TARGET_COMPONENT)
    if secondary is None or primary is None:
        return
    _ownType(secondary)
    if primary.pointId and secondary.primaryId != primary.pointId:
        secondary.primaryId = primary.pointId
        secondary.pointId = ""
    desired = desiredSecondary(entity)
    target = desired[0] if desired is not None else [0, 0, 0]
    if list(secondary.targetTrack or ()) == target:
        return
    _dropSecondary(entity, secondary)
    secondary.targetTrack = target
    secondary.bezierTarget = []
    secondary.bezierSegment = -1
    secondary.migrationData = {}
    if desired is not None:
        secondary.targetDirection = not bool(primary.targetDirection)


def _dropSecondary(entity, secondary):
    point = _secondaryOf(entity)
    if point is None:
        return
    graph = MANAGER.getGraph(point.edgeLocation[0]) if point.edgeLocation else None
    point.removeFromAllGraphs()
    forget(MANAGER.trains.values(), TrackCouplers.POINT_TYPE, point.pointId)
    for train in MANAGER.trains.values():
        if train.id == point.currentTrain or (graph is not None and train.graph is graph):
            train.updateSignalBlocks = True


def _ownType(secondary):
    if secondary.pointType != TrackCouplers.POINT_TYPE:
        secondary.pointType = TrackCouplers.POINT_TYPE


def ensureSecondary(entity):
    secondary = entity.getComponent(SECONDARY)
    if secondary is None or not any(secondary.targetTrack or ()):
        return None
    _ownType(secondary)
    if not secondary.pointId:
        secondary.pointId = uuid.uuid4().hex
    point = createEdgePoint(MANAGER, entity, secondary)
    if isinstance(point, RailwaysTrackCoupler):
        point.secondary = True
    return point


def pointsCheck(entity, primaryPoint, secondaryPoint):
    primary = entity.getComponent(TARGET_COMPONENT)
    secondary = entity.getComponent(SECONDARY)
    shape = _shapeAt(entity, primary) if primary is not None else None
    if shape is None or secondary is None or shape != _shapeAt(entity, secondary):
        return False, TrackCouplers.PROBLEM_SHAPES
    if primaryPoint is None or secondaryPoint is None:
        return False, TrackCouplers.PROBLEM_MISSING
    locations = []
    for comp in (primary, secondary):
        loc = locate(MANAGER, entity.dimensionId, globalTargetPos(entity, comp), bool(comp.targetDirection), None)
        if loc is None:
            return False, TrackCouplers.PROBLEM_NO_GRAPH
        locations.append(loc)
    if locations[0].graph is not locations[1].graph:
        return False, TrackCouplers.PROBLEM_GRAPHS
    edges = [getattr(loc, "edge", None) for loc in locations]
    if edges[0] is None or edges[1] is None:
        return False, TrackCouplers.PROBLEM_NO_EDGE
    if option("strictCoupler") and not TrackCouplers.sharesNode(edges[0], edges[1]):
        return False, TrackCouplers.PROBLEM_EDGES
    return True, ""


def pointsOk(entity, primaryPoint, secondaryPoint):
    return pointsCheck(entity, primaryPoint, secondaryPoint)[0]


def _onPoint(point, target):
    def onPoint(carriage, leading):
        bogey = carriage.leadingBogey() if leading else carriage.trailingBogey()
        first, second = (bogey.leading(), bogey.trailing()) if leading else (bogey.trailing(), bogey.leading())
        nodes = (first.node1, first.node2, second.node1, second.node2)
        isPrimary = any(node is not None and point.isPrimary(node) for node in nodes)
        graph = carriage.train.graph
        return TrackCouplers.wheelOnPoint(isPrimary, (first.getPosition(graph), second.getPosition(graph)), target)
    return onPoint


def _ends(carriage, leading):
    point = carriage.getLeadingPoint() if leading else carriage.getTrailingPoint()
    return point.getPosition(carriage.train.graph)


def operationOf(entity):
    comp = entity.getComponent(COMPONENT)
    points = (_primaryOf(entity), _secondaryOf(entity))
    targets = (entity.getComponent(TARGET_COMPONENT), entity.getComponent(SECONDARY))
    checks = []
    for point, target in zip(points, targets):
        checks.append(_onPoint(point, globalTargetPos(entity, target)) if point is not None and target is not None else None)

    def onPoint(carriage, which, leading):
        check = checks[which]
        return check is not None and check(carriage, leading)

    states = tuple((point.isActivated(), point.currentTrain) if point is not None else None for point in points)
    return TrackCouplers.operationInfo(states, MANAGER.trains.get, onPoint, _ends,
                                       comp.mode if comp is not None else TrackCouplers.BOTH)


def operate(entity):
    operation, front, back, _error = operationOf(entity)
    if operation == TrackCouplers.DECOUPLING:
        train = front.train
        splitTrain(train, len(train.carriages) - train.carriages.index(back))
    elif operation == TrackCouplers.COUPLING and front.train is not back.train:
        desired = desiredSecondary(entity)
        spacing = desired[1] if desired is not None else int(entity.getComponent(COMPONENT).spacing)
        base = entity.blockPos
        combineTrains(front.train, back.train, (base[0] + 0.5, base[1] + 1.0, base[2] + 0.5), entity.dimensionId,
                      spacing)


def _powered(pos, dimensionId):
    redstone = compFactory.CreateRedStone(levelId)
    blockInfo = compFactory.CreateBlockInfo(levelId)
    for dx, dy, dz in _OFFSETS:
        neighbor = (pos[0] + dx, pos[1] + dy, pos[2] + dz)
        if (blockInfo.GetBlockNew(neighbor, dimensionId) or {}).get("name") == AIR:
            continue
        if int(redstone.GetStrength(neighbor, dimensionId) or 0) > 0:
            return True
    return False


def _mode(entity):
    states = compFactory.CreateBlockState(levelId).GetBlockStates(tuple(int(v) for v in entity.blockPos),
                                                                  entity.dimensionId) or {}
    mode = states.get(TrackCouplers.STATE_MODE)
    return mode if mode in TrackCouplers.MODES else None


def _trainName(point):
    train = MANAGER.trains.get(point.currentTrain) if point is not None and point.isActivated() else None
    return TrackCouplers.trainName(train.name) if train is not None else ""


def refresh(entity, checkPoints):
    comp = entity.getComponent(COMPONENT)
    updateSecondary(entity)
    mode = _mode(entity)
    if mode is not None and comp.mode != mode:
        comp.mode = mode
    primaryPoint, secondaryPoint = _primaryOf(entity), _secondaryOf(entity)
    if checkPoints:
        ok, problem = pointsCheck(entity, primaryPoint, secondaryPoint)
        if comp.pointsOk != ok:
            comp.pointsOk = ok
        if comp.problem != problem:
            comp.problem = problem
    operation, _front, _back, error = operationOf(entity)
    for name, value in (("operation", operation), ("error", error or ""), ("train1", _trainName(primaryPoint)),
                        ("train2", _trainName(secondaryPoint)),
                        ("shape1", _shapeAt(entity, entity.getComponent(TARGET_COMPONENT)) or ""),
                        ("shape2", _shapeAt(entity, entity.getComponent(SECONDARY)) or "")):
        if getattr(comp, name) != value:
            setattr(comp, name, value)


class RailwaysTrackCouplerSystem(System):
    requiredComponents = [COMPONENT, TARGET_COMPONENT, SECONDARY]

    def __init__(self, world):
        super(RailwaysTrackCouplerSystem, self).__init__(world)
        self._tick = 0

    def update(self, dt=0):
        self._tick += 1
        for entity in list(self._matchedEntities):
            if entity.active and entity.blockPos is not None:
                self._tickCoupler(entity)

    def _tickCoupler(self, entity):
        comp = entity.getComponent(COMPONENT)
        phase = (self._tick + hash(entity.id)) % (LAZY_TICKS * OK_EVERY)
        if phase % LAZY_TICKS == 0:
            refresh(entity, phase == 0)
        ensureSecondary(entity)
        if phase % REDSTONE_TICKS:
            return
        powered = _powered(tuple(int(v) for v in entity.blockPos), entity.dimensionId)
        if powered == bool(comp.powered):
            return
        comp.powered = powered
        if powered:
            operate(entity)

    def onEntityRemoved(self, entity):
        super(RailwaysTrackCouplerSystem, self).onEntityRemoved(entity)
        point = _secondaryOf(entity)
        if point is not None:
            point.blockEntityRemoved(tuple(entity.blockPos), False)


def _isWrench(ctx):
    return ctx.handItemName == WRENCH and not ctx.sneaking and ctx.blockName == TrackCouplers.BLOCK


def _wrench(ctx):
    pos = tuple(int(v) for v in ctx.blockPos)
    entity = ServerWorld().getEntityByPos(pos, ctx.dimensionId)
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    if comp is None or not checkCooldown(ctx.playerId, ("railways_coupler_wrench", pos, ctx.dimensionId)):
        return True
    mode = TrackCouplers.nextMode(_mode(entity) or comp.mode)
    if compFactory.CreateBlockState(levelId).SetBlockStates(pos, {TrackCouplers.STATE_MODE: mode}, ctx.dimensionId):
        comp.mode = mode
        if ctx.playerId:
            compFactory.CreateGame(levelId).SetOneTipMessage(ctx.playerId, TrackCouplers.modeName(mode))
    return True


def onSetSpacing(blockPos, dimensionId, value, playerId):
    entity = ServerWorld().getEntityByPos(tuple(int(v) for v in blockPos), dimensionId)
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    spacing = TrackCouplers.clampSpacing(value)
    if comp is None or int(comp.spacing) == spacing:
        return False
    comp.spacing = spacing
    refresh(entity, False)
    return True


def registerTrackCouplers(ctx):
    registerBlocks(ctx.ext)
    EdgePointType.register(TrackCouplers.POINT_TYPE, RailwaysTrackCoupler)
    addCoexistingType(TrackCouplers.POINT_TYPE)
    addStraightOnlyType(TrackCouplers.POINT_TYPE)
    addOccupiedType(TrackCouplers.POINT_TYPE)
    TARGETING_ITEMS[TrackCouplers.BLOCK] = TrackCouplers.POINT_TYPE
    type("RailwaysTrackCouplerPlacement", (_TrackTargetPlacement,), {"BLOCK_ID": TrackCouplers.BLOCK})
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysTrackCouplerSystem)
    _registerHandler(80, _isWrench, _wrench)
    registerValueBoxes(ctx.ext)
    if ctx.hasCapability("display_sources"):
        ctx.ext.display.registerSource(TrackCouplers.SOURCE_ID, RailwaysTrackCouplerDisplaySource())
        ctx.ext.display.attachSource(TrackCouplers.BLOCK, TrackCouplers.SOURCE_ID)


def _unicode(value):
    return value.decode("utf-8") if isinstance(value, bytes) else value


class RailwaysTrackCouplerDisplaySource(DisplaySource):

    ID = TrackCouplers.SOURCE_ID
    PASSIVE_REFRESH_TICKS = TrackCouplers.SOURCE_REFRESH_TICKS

    def getName(self):
        return _unicode(TrackCouplers.TEXTS["display_source.track_coupler_info"])

    def provideText(self, ctx, stats):
        if stats.maxRows < 2:
            return [text("display_source.boiler.not_enough_space") + text("display_source.boiler.for_boiler_status")]
        entity = ServerWorld().getEntityByPos(tuple(int(v) for v in ctx.sourcePos()), ctx.dimensionId)
        if entity is None or entity.getComponent(COMPONENT) is None:
            return list(EMPTY)
        operation, front, back, error = operationOf(entity)
        names = [TrackCouplers.trainName(c.train.name) if c is not None else "" for c in (front, back)]
        return [toText(_unicode(line)) for line in TrackCouplers.sourceLines(operation, names[0], names[1], error)]
