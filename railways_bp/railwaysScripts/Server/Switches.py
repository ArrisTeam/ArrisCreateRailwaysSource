# -*- coding: utf-8 -*-

from ..CreateSDK.DisplayLinks import SingleLineDisplaySource
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.ItemUseOverrides import addItemUseOverrideBlocks
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.ServerWorldAccess import ServerWorld
from ..CreateSDK.TrackSwitches import (MANAGER, EdgePointType, SingleBlockEntityEdgePoint, TrackNodeLocation,
                                       _TrackTargetPlacement, addCoexistingType, addStraightOnlyType, notifyTrains)
from ..CreateSDK.TrackTargets import TARGETING_ITEMS
from ..CreateSDK.Wrenching import _playWrenchRotateSound, mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..QuModLibs.Systems.Loader.Server import LoaderSystem
from ..Shared import Switches
from ..Shared.SwitchEcs import COMPONENT, EXIT_BITS, poseMountedTile, registerBlocks
from .Configs import option
from .EventListen import listenServerEvent
from .HandSwing import NO_SWING
from .NeighborPower import SETTLE_TICKS, SLOW_TICKS, NeighborPower, unsure

compFactory = serverApi.GetEngineCompFactory()
WRENCH = "create:wrench"
ARROW = "minecraft:arrow"
TARGET_COMPONENT = "TrackTargetComponent"
UPDATE_TICKS = 10
REDSTONE_TICKS = 2
SYSTEM_PRIORITY = 41
USE_COOLDOWN = 0.25
_HORIZONTAL = {"south": 0, "west": 1, "north": 2, "east": 3}
_HORIZONTAL_INDEX = {0: 3, 1: 4, 2: 2, 3: 5}
MESSAGES = Switches.AUTO_MODE_TEXTS
_neighbors = NeighborPower()


def _distSq(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


class RailwaysTrackSwitch(SingleBlockEntityEdgePoint):

    def __init__(self):
        super(RailwaysTrackSwitch, self).__init__()
        self.switchPoint = None
        self.byState = {}
        self.state = Switches.NORMAL
        self.automatic = False
        self.locked = False
        self.autoTrainsSwitch = False
        self.ticks = 0

    def blockEntityAdded(self, entity, front):
        super(RailwaysTrackSwitch, self).blockEntityAdded(entity, front)
        comp = entity.getComponent(COMPONENT)
        self.automatic = Switches.BLOCKS.get(entity.blockName, False)
        if comp is not None:
            self.locked = bool(comp.locked)
            self.autoTrainsSwitch = comp.autoMode == Switches.AUTO
        self._bodyManager = getattr(entity, 'bodyRailwayManager', None)
        located = pointLocation(self)
        if located is not None:
            calculateExits(self, located)
            if self._bodyManager is None:
                notifyTrains(located[0], located[1])

    def onRemoved(self, graph):
        self.setEdgesActive(graph)
        self.byState = {}
        self.removeFromAllGraphs()


    def exitFlags(self):
        return dict.fromkeys(self.byState, True)

    def updateExits(self, switchPoint, exits):
        self.switchPoint = switchPoint
        if self.edgeLocation is None or switchPoint is None:
            self.byState = {}
            return
        lookup = {exit_.getLocation(): exit_ for exit_ in exits}
        byLocation = Switches.classifyExits(self.edgeLocation[0].getLocation(), self.edgeLocation[1].getLocation(),
                                            switchPoint.getLocation(), list(lookup))
        self.byState = {state: lookup[location] for state, location in byLocation.items()}
        self.state = Switches.validState(self.state, self.exitFlags())

    def setSwitchState(self, state):
        if state in self.byState and state != self.state:
            self.state = state
            self.ticks = UPDATE_TICKS
            if getattr(self, '_bodyManager', None) is None:
                MANAGER.markTracksDirty()
            return True
        return False

    def trySetSwitchState(self, state):
        return False if self.locked else self.setSwitchState(state)

    def stateAt(self, location):
        return Switches.stateForExit(self.byState, location)


    def tick(self, graph, preTrains):
        if not preTrains:
            return
        self.ticks += 1
        if self.ticks < UPDATE_TICKS:
            return
        self.ticks = 0
        self.updateEdges(graph)
        if self.automatic:
            self.switchForEdges(graph)

    def _branchEdges(self, graph, exit_):
        toNode = graph.locateNode(exit_)
        connections = graph.getConnectionsFrom(toNode) if toNode is not None else None
        if not connections or self.switchPoint is None:
            return ()
        frm = self.switchPoint.getLocation()
        closestNode, closestEdge, best = None, None, None
        for otherNode, edge in connections.items():
            distance = _distSq(otherNode.location.getLocation(), frm)
            if best is None or distance < best:
                closestNode, closestEdge, best = otherNode, edge, distance
        return closestEdge, graph.getConnection(closestNode, toNode)

    def updateEdges(self, graph, forceActive=False):
        target = self.byState.get(self.state)
        automatic = (not forceActive) and self.automatic and not self.locked and self.autoTrainsSwitch
        for exit_ in list(self.byState.values()):
            for edge in self._branchEdges(graph, exit_):
                if edge is not None:
                    edge.edgeData.setEnabled(forceActive or exit_ is target)
                    edge.edgeData.setAutomatic(automatic)

    def setEdgesActive(self, graph):
        self.updateEdges(graph, True)

    def switchForEdges(self, graph):
        best, bestPriority = None, -100
        for exit_ in list(self.byState.values()):
            for edge in self._branchEdges(graph, exit_):
                data = edge.edgeData if edge is not None else None
                if data is None or not data.isAutomaticallySelected():
                    continue
                if data.getAutomaticallySelectedPriority() > bestPriority:
                    best, bestPriority = exit_, data.getAutomaticallySelectedPriority()
                data.ackAutomaticSelection()
        if best is not None:
            for state, exit_ in self.byState.items():
                if exit_ is best:
                    self.setSwitchState(state)
                    break


    def toDict(self):
        data = super(RailwaysTrackSwitch, self).toDict()
        data["switchPoint"] = self.switchPoint.toList() if self.switchPoint is not None else None
        data["exits"] = {state: exit_.toList() for state, exit_ in self.byState.items()}
        data["state"] = self.state
        data["automatic"] = self.automatic
        data["locked"] = self.locked
        data["autoTrains"] = self.autoTrainsSwitch
        return data

    def readDict(self, data, migration=False):
        super(RailwaysTrackSwitch, self).readDict(data, migration)
        location = TrackNodeLocation
        state = data.get("state")
        self.state = state if state in Switches.STATES else Switches.NORMAL
        self.automatic = bool(data.get("automatic"))
        self.locked = bool(data.get("locked"))
        self.autoTrainsSwitch = bool(data.get("autoTrains"))
        point = data.get("switchPoint")
        self.switchPoint = location.fromList(point) if point else None
        self.byState = {state: location.fromList(exit_) for state, exit_ in (data.get("exits") or {}).items()
                        if state in Switches.STATES}
        if migration:
            self.switchPoint, self.byState = None, {}


def pointLocation(point):
    edgeLocation = point.edgeLocation
    manager = getattr(point, '_bodyManager', None) or MANAGER
    graph = manager.getGraph(edgeLocation[0]) if edgeLocation else None
    if graph is None:
        return None
    edge = graph.getConnection(graph.locateNode(edgeLocation[0]), graph.locateNode(edgeLocation[1]))
    if edge is None:
        return None
    return graph, edge, point.position


def calculateExits(point, located):
    graph, edge, position = located
    exits = []
    for other in (graph.getConnectionsFrom(edge.node2) or {}).values():
        if other is edge:
            continue
        if other.node1.location == edge.node2.location and other.node2.location == edge.node1.location:
            continue
        if not any(other.node2.location == known for known in exits):
            exits.append(other.node2.location)
    if abs(position - (edge.getLength() - 0.5)) > 0.5:
        exits = []
    point.updateExits(edge.node2.location, exits)


def _switchOf(entity):
    system = ServerWorld().getSystem("TrackTargetSystem")
    point = system.edgePointOf(entity) if system is not None else None
    return point if isinstance(point, RailwaysTrackSwitch) else None


def _relativeIndex(facing, direction):
    return _HORIZONTAL_INDEX[(direction + _HORIZONTAL.get(facing, 0)) % 4]


def checkRedstoneInputs(entity, comp, point, recheck=True, settling=False):
    pos = tuple(int(v) for v in entity.blockPos)
    applyPower(entity, comp, point, _neighbors.read(entity.id, pos, entity.dimensionId, recheck), settling)


def applyPower(entity, comp, point, power, settling=False):
    previous = int(comp.power or 0)
    if previous & ~power:
        power |= unsure(tuple(int(v) for v in entity.blockPos), entity.dimensionId, previous & ~power, settling)
    if power != previous:
        comp.power = power
    locked = bool(power & 2)
    if bool(comp.locked) != locked:
        comp.locked = locked
    if point is None:
        return
    point.locked = locked
    rising = power & ~previous
    if settling or not rising:
        return
    south, west, north, east = (rising >> _relativeIndex(comp.facing, direction) & 1 for direction in range(4))
    if east or west:
        point.setSwitchState(Switches.NORMAL)
    elif north:
        point.setSwitchState(Switches.REVERSE_RIGHT)
    elif south:
        point.setSwitchState(Switches.REVERSE_LEFT)
    elif rising & 1:
        point.setSwitchState(Switches.nextStateFor(point.state, point.exitFlags()))


class RailwaysSwitchSystem(System):
    requiredComponents = [COMPONENT, TARGET_COMPONENT]

    def __init__(self, world):
        super(RailwaysSwitchSystem, self).__init__(world)
        self._tick = 0
        self._graphs = {}
        self._ages = {}

    def onEntityAdded(self, entity):
        super(RailwaysSwitchSystem, self).onEntityAdded(entity)
        self._ages[entity.id] = 0

    def update(self, dt=0):
        self._tick += 1
        for entity in list(self._matchedEntities):
            if entity.active:
                self._tickSwitch(entity)

    def _tickSwitch(self, entity):
        comp = entity.getComponent(COMPONENT)
        point = _switchOf(entity)
        phase = (self._tick + hash(entity.id)) % UPDATE_TICKS
        age = self._ages.get(entity.id, 0)
        if age < SETTLE_TICKS:
            self._ages[entity.id] = age + 1
        first = age == 0
        if first or phase == 0:
            facing = _facing(entity)
            if facing and comp.facing != facing:
                comp.facing = facing
        for power in _neighbors.noted(entity.id):
            applyPower(entity, comp, point, power, age < SETTLE_TICKS)
        if first or phase % REDSTONE_TICKS == 0:
            checkRedstoneInputs(entity, comp, point, first or (self._tick + hash(entity.id)) % SLOW_TICKS == 0,
                                age < SETTLE_TICKS)
        if point is None:
            if comp.state != Switches.NORMAL:
                comp.state = Switches.NORMAL
            return
        point.locked = bool(comp.locked)
        point.automatic = Switches.BLOCKS.get(entity.blockName, False)
        point.autoTrainsSwitch = comp.autoMode == Switches.AUTO
        if phase == 0:
            located = pointLocation(point)
            if located is not None:
                calculateExits(point, located)
                self._graphs[entity.id] = located[0]
        exits = sum(EXIT_BITS[state] for state in point.byState)
        if comp.state != point.state:
            comp.state = point.state
        if comp.exits != exits:
            comp.exits = exits

    def _forget(self, entity):
        self._ages.pop(entity.id, None)
        _neighbors.forget(entity.id)
        return self._graphs.pop(entity.id, None)

    def onEntityRemoved(self, entity):
        super(RailwaysSwitchSystem, self).onEntityRemoved(entity)
        graph = self._forget(entity)
        point = _switchOf(entity)
        if graph is not None and point is not None:
            point.setEdgesActive(graph)

    def onEntitySilentRemoved(self, entity):
        super(RailwaysSwitchSystem, self).onEntitySilentRemoved(entity)
        self._forget(entity)


def _facing(entity):
    states = compFactory.CreateBlockState(levelId).GetBlockStates(tuple(int(v) for v in entity.blockPos),
                                                                  entity.dimensionId) or {}
    return states.get(Switches.STATE_FACING)


def _compAt(pos, dimensionId):
    entity = ServerWorld().getEntityByPos(tuple(int(v) for v in pos), dimensionId)
    return entity.getComponent(COMPONENT) if entity is not None else None


def _isUse(ctx):
    return ctx.blockName in Switches.BLOCKS and ctx.handItemName != WRENCH


def _use(ctx):
    entity = ServerWorld().getEntityByPos(tuple(int(v) for v in ctx.blockPos), ctx.dimensionId)
    if entity is None:
        return True
    if not checkCooldown(ctx.playerId, ("railways_switch", tuple(ctx.blockPos), ctx.dimensionId), USE_COOLDOWN):
        return True
    point = _switchOf(entity)
    if point is None or point.locked:
        return True
    constraint = Switches.TO_LEFT if ctx.sneaking else Switches.TO_RIGHT
    point.setSwitchState(Switches.nextStateFor(point.state, point.exitFlags(), constraint))
    return True


def cycle(dimensionId, pos):
    entity = ServerWorld().getEntityByPos(tuple(int(v) for v in pos), dimensionId)
    if entity is None or entity.blockName not in Switches.BLOCKS:
        return False
    point = _switchOf(entity)
    return point is not None and point.trySetSwitchState(Switches.nextStateFor(point.state, point.exitFlags()))


def _onProjectileHit(args):
    if args.get("hitTargetType") != "BLOCK":
        return
    projectileId = args.get("id")
    dimensionId = compFactory.CreateDimension(projectileId).GetEntityDimensionId()
    pos = (int(args.get("blockPosX", 0)), int(args.get("blockPosY", 0)), int(args.get("blockPosZ", 0)))
    if (compFactory.CreateBlockInfo(levelId).GetBlockNew(pos, dimensionId) or {}).get("name") not in Switches.BLOCKS:
        return
    cycle(dimensionId, pos)
    if compFactory.CreateEngineType(projectileId).GetEngineTypeStr() == ARROW:
        LoaderSystem.getSystem().DestroyEntity(projectileId)


def _isWrench(ctx):
    return ctx.handItemName == WRENCH and not ctx.sneaking and ctx.blockName in Switches.BLOCKS


def _wrench(ctx):
    if not mayBuild(serverApi, ctx.playerId):
        return None
    pos = tuple(int(v) for v in ctx.blockPos)
    entity = ServerWorld().getEntityByPos(pos, ctx.dimensionId)
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    if comp is None or not checkCooldown(ctx.playerId, ("railways_switch_wrench", pos, ctx.dimensionId)):
        return NO_SWING
    facing = _facing(entity) or comp.facing
    if Switches.BLOCKS[ctx.blockName] and Switches.hitsAutoBox(facing, (ctx.clickX, ctx.clickY, ctx.clickZ)):
        comp.autoMode = Switches.MANUAL if comp.autoMode == Switches.AUTO else Switches.AUTO
        compFactory.CreateGame(levelId).SetOneTipMessage(ctx.playerId, MESSAGES[comp.autoMode])
        return True
    turned = Switches.wrenchedFacing(facing, ctx.clickedFace)
    if turned is not None and compFactory.CreateBlockState(levelId).SetBlockStates(pos, {Switches.STATE_FACING: turned},
                                                                                   ctx.dimensionId):
        comp.facing = turned
        _playWrenchRotateSound(pos, dimensionId=ctx.dimensionId)
    return True


def _copySettings(ctx):
    comp = _compAt(ctx["pos"], ctx["dimensionId"]) if ctx.get("entityId") is None else None
    return {Switches.CLIPBOARD_KEY: Switches.clipboardData(comp.autoMode)} if comp is not None else None


def _pasteSettings(ctx, values):
    comp = _compAt(ctx["pos"], ctx["dimensionId"]) if ctx.get("entityId") is None else None
    mode = Switches.clipboardMode(values.get(Switches.CLIPBOARD_KEY))
    if comp is None or mode is None or not mayBuild(serverApi, ctx["playerId"]):
        return False
    if comp.autoMode != mode:
        comp.autoMode = mode
    return True


def registerSwitches(ctx):
    registerBlocks(ctx.ext)
    poseMountedTile(ctx)
    EdgePointType.register(Switches.POINT_TYPE, RailwaysTrackSwitch)
    addCoexistingType(Switches.POINT_TYPE)
    addStraightOnlyType(Switches.POINT_TYPE, slopes=False)
    for block in Switches.BLOCKS:
        TARGETING_ITEMS[block] = Switches.POINT_TYPE
        type("RailwaysSwitchPlacement_" + block.split(":")[1], (_TrackTargetPlacement,),
             {"BLOCK_ID": block, "maxRange": _placementRange})
    _neighbors.connect(ctx, Switches.BLOCKS)
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysSwitchSystem)
    _registerHandler(80, _isWrench, _wrench)
    _registerHandler(0, _isUse, _use, True)
    if ctx.hasCapability("item_use_override_blocks"):
        addItemUseOverrideBlocks(sorted(Switches.BLOCKS))
    listenServerEvent("ProjectileDoHitEffectEvent", _onProjectileHit)
    if ctx.hasCapability("clipboard_settings"):
        ctx.ext.clipboard.registerSettings(Switches.BRASS_SWITCH, (Switches.CLIPBOARD_KEY,), _copySettings, _pasteSettings)
    if ctx.hasCapability("display_sources"):
        ctx.ext.display.registerSource(Switches.SOURCE_ID, RailwaysSwitchDisplaySource())
        for block in Switches.BLOCKS:
            ctx.ext.display.attachSource(block, Switches.SOURCE_ID)


def _placementRange(placement, sel):
    return float(option("switchPlacementRange"))


def _unicode(value):
    return value.decode("utf-8") if isinstance(value, bytes) else value


class RailwaysSwitchDisplaySource(SingleLineDisplaySource):

    ID = Switches.SOURCE_ID
    PASSIVE_REFRESH_TICKS = Switches.SOURCE_REFRESH_TICKS

    def getName(self):
        return _unicode(Switches.TEXTS["display_source.track_switch_andesite_source"])

    def provideLine(self, ctx, stats):
        entity = ServerWorld().getEntityByPos(tuple(int(v) for v in ctx.sourcePos()), ctx.dimensionId)
        comp = entity.getComponent(COMPONENT) if entity is not None else None
        return _unicode(Switches.sourceText(str(comp.state))) if comp is not None else u""

    def allowsLabeling(self, ctx):
        return True
