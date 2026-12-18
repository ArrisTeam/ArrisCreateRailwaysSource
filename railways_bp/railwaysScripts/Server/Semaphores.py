# -*- coding: utf-8 -*-

from ..CreateSDK.DisplayLinks import DisplayTarget, DisplayTargetStats, SingleLineDisplaySource
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Girders import defaultStates as girderDefaultStates
from ..CreateSDK.PlacementHelpers import IPlacementHelper, PlacementOffset, getRegistry
from ..CreateSDK.Placements import PlacementRules
from ..CreateSDK.Replaceable import isReplaceableName
from ..CreateSDK.ServerWorldAccess import ServerWorld
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Semaphores
from ..Shared.SemaphoreEcs import COMPONENT, registerBlocks
from .Configs import option

compFactory = serverApi.GetEngineCompFactory()
SIGNAL_COMPONENT = "SignalComponent"
LEGACY_FENCE_ITEM = "minecraft:fence"
SYSTEM_PRIORITY = 545
_links = {}
_overrides = {}
_tick = [0]


def registerSemaphores(ctx):
    registerBlocks(ctx.ext)
    _registerSystem()
    type("RailwaysSemaphorePlacement_semaphore", (RailwaysSemaphorePlacement,), {"BLOCK_ID": Semaphores.SEMAPHORE})
    registry = getRegistry()
    for helper, item, block in ((RailwaysSemaphoreHelper(), Semaphores.SEMAPHORE, "minecraft:oak_fence"),
                                (RailwaysSemaphorePoleHelper(), "minecraft:oak_fence", Semaphores.SEMAPHORE)):
        if not any(type(existing).__name__ == type(helper).__name__ for existing in registry.findMatchingHelpers(item, block)):
            registry.register(helper)
    if ctx.hasCapability("display_targets"):
        ctx.ext.display.registerTarget(Semaphores.SEMAPHORE_TARGET_ID, RailwaysSemaphoreDisplayTarget())
        ctx.ext.display.attachTarget(Semaphores.SEMAPHORE, Semaphores.SEMAPHORE_TARGET_ID)
    if ctx.hasCapability("display_sources"):
        ctx.ext.display.registerSource(Semaphores.SIGNAL_SOURCE_ID, RailwaysSignalDisplaySource())
        ctx.ext.display.attachSource(Semaphores.SIGNAL_BLOCK, Semaphores.SIGNAL_SOURCE_ID)
    if ctx.hasCapability("contraption_mounted_visuals"):
        ctx.ext.contraptions.registerMountedVisualData(Semaphores.SEMAPHORE)


def _registerSystem():
    @registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)
    class RailwaysSemaphoreSystem(System):
        requiredComponents = [COMPONENT]

        def onEntityAdded(self, entity):
            super(RailwaysSemaphoreSystem, self).onEntityAdded(entity)
            _syncPose(entity)
            spreadUpsideDown(entity)
            _reconnect(entity)

        def onEntityRemoved(self, entity):
            _forget(entity.id)
            super(RailwaysSemaphoreSystem, self).onEntityRemoved(entity)

        def onEntitySilentRemoved(self, entity):
            _forget(entity.id)
            super(RailwaysSemaphoreSystem, self).onEntitySilentRemoved(entity)

        def update(self, dt=0):
            _tick[0] += 1
            for entity in list(self._matchedEntities):
                if entity.active and entity.blockPos is not None:
                    tickSemaphore(entity, _tick[0])


def _forget(entityId):
    _links.pop(entityId, None)
    _overrides.pop(entityId, None)


def tickSemaphore(entity, tick):
    comp = entity.getComponent(COMPONENT)
    if comp is None:
        return
    override = _overrides.get(entity.id)
    if override is not None:
        override[0] -= 1
        if override[0] > 0:
            state = _signalState(override[2], entity.dimensionId) if override[2] is not None else override[1]
            _show(comp, state, override[3])
            return
        _overrides.pop(entity.id, None)
        _reconnect(entity)
    elif (tick + hash(entity.id)) % Semaphores.LAZY_TICKS == 0:
        _syncPose(entity)
        _reconnect(entity)
    signalPos, distant = _links.get(entity.id, (None, False))
    if signalPos is None:
        _show(comp, None, False)
        return
    _show(comp, _signalState(signalPos, entity.dimensionId), distant)


def _show(comp, state, distant):
    _set(comp, "armUp", Semaphores.armRaised(state, distant))
    _set(comp, "valid", Semaphores.isValidState(state))
    _set(comp, "distant", bool(distant))


def _set(comp, field, value):
    if getattr(comp, field) != value:
        setattr(comp, field, value)


def _reconnect(entity):
    comp = entity.getComponent(COMPONENT)
    if comp is None:
        return
    pos, dimensionId = tuple(int(v) for v in entity.blockPos), entity.dimensionId
    constantOrder = Semaphores.constantOrderOf(comp.upsideDown, option("flipYellowOrder"))
    signalPos, distant, searchUp = Semaphores.connect(pos, bool(comp.searchUp), lambda at: _kindAt(at, dimensionId),
                                                      lambda at: _searchesUpAt(at, dimensionId), constantOrder)
    _set(comp, "searchUp", bool(searchUp))
    _links[entity.id] = (signalPos, distant)


def _kindAt(pos, dimensionId):
    name = (compFactory.CreateBlockInfo(levelId).GetBlockNew(pos, dimensionId) or {}).get("name")
    return Semaphores.kindOf(name, name == Semaphores.SIGNAL_BLOCK)


def _searchesUpAt(pos, dimensionId):
    entity = ServerWorld().getEntityByPos(pos, dimensionId)
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    return bool(comp.searchUp) if comp is not None else False


def _signalState(pos, dimensionId):
    entity = ServerWorld().getEntityByPos(tuple(int(v) for v in pos), dimensionId)
    if entity is None or entity.blockName != Semaphores.SIGNAL_BLOCK:
        return None
    comp = entity.getComponent(SIGNAL_COMPONENT)
    return Semaphores.stateOf(comp.state) if comp is not None else None


def _syncPose(entity):
    comp = entity.getComponent(COMPONENT)
    if comp is None:
        return
    states = compFactory.CreateBlockState(levelId).GetBlockStates(tuple(int(v) for v in entity.blockPos),
                                                                  entity.dimensionId) or {}
    facing = states.get(Semaphores.STATE_FACING)
    _set(comp, "facing", str(facing) if facing in Semaphores.STEP else "south")
    _set(comp, "flipped", bool(states.get(Semaphores.STATE_FLIPPED, False)))
    _set(comp, "upsideDown", bool(states.get(Semaphores.STATE_UPSIDE_DOWN, False)))


def spreadUpsideDown(entity):
    comp = entity.getComponent(COMPONENT)
    if comp is None:
        return
    pos, dimensionId = tuple(int(v) for v in entity.blockPos), entity.dimensionId
    blockState = compFactory.CreateBlockState(levelId)
    value = bool(comp.upsideDown)
    for other in Semaphores.columnSemaphores(pos, lambda at: _kindAt(at, dimensionId)):
        states = blockState.GetBlockStates(other, dimensionId) or {}
        if bool(states.get(Semaphores.STATE_UPSIDE_DOWN, False)) != value:
            blockState.SetBlockStates(other, {Semaphores.STATE_UPSIDE_DOWN: value}, dimensionId)


def applyOverride(entity, state, ticks, distant, signalPos):
    comp = entity.getComponent(COMPONENT)
    if comp is None:
        return
    _overrides[entity.id] = [int(ticks), state, signalPos, bool(distant)]
    current = _signalState(signalPos, entity.dimensionId) if signalPos is not None else state
    _show(comp, current, distant)


def _yaw(playerId):
    rot = compFactory.CreateRot(playerId).GetRot() if playerId else None
    return float(rot[1]) if rot else None


class RailwaysSemaphorePlacement(PlacementRules):

    BLOCK_ID = ""

    def onPlace(self, args):
        yaw = _yaw(args.get("entityId"))
        if yaw is None:
            return
        states = Semaphores.placedStates(yaw, args.get("face"), bool(option("simplifiedPlacement")))
        aux = compFactory.CreateBlockState(levelId).GetBlockAuxValueFromStates(self.BLOCK_ID, states)
        if aux is not None and aux >= 0:
            args["auxData"] = aux


def _replaceable(pos, dimensionId):
    return isReplaceableName((compFactory.CreateBlockInfo(levelId).GetBlockNew(pos, dimensionId) or {}).get("name", ""))


def _hitAbove(clickPos):
    return float((clickPos or (0.5, 0.5, 0.5))[1]) >= 0.5


def _helperTarget(pos, clickPos, dimensionId):
    return Semaphores.helperTarget(tuple(int(v) for v in pos), _hitAbove(clickPos), lambda at: _replaceable(at, dimensionId))


class RailwaysSemaphoreHelper(IPlacementHelper):

    def getItemPredicate(self):
        return [Semaphores.SEMAPHORE]

    def getStatePredicate(self):
        return sorted(Semaphores.POLES | frozenset((Semaphores.SEMAPHORE,)))

    def getOffset(self, playerId, pos, blockName, blockAuxValue, face, clickPos, itemDict, dimensionId):
        yaw = _yaw(playerId)
        simplified = bool(option("simplifiedPlacement"))
        states = Semaphores.helperStates(int(face), yaw, _hitAbove(clickPos), simplified) if yaw is not None else None
        target = _helperTarget(pos, clickPos, dimensionId) if states is not None else None
        if target is None:
            return PlacementOffset.fail()
        return PlacementOffset.success(target, Semaphores.SEMAPHORE, states=states)


class RailwaysSemaphorePoleHelper(IPlacementHelper):

    def getItemPredicate(self):
        return sorted(Semaphores.POLE_ITEMS | frozenset((LEGACY_FENCE_ITEM,)))

    def getStatePredicate(self):
        return [Semaphores.SEMAPHORE]

    def getOffset(self, playerId, pos, blockName, blockAuxValue, face, clickPos, itemDict, dimensionId):
        itemName = (itemDict or {}).get("newItemName") or (itemDict or {}).get("itemName") or ""
        if itemName not in Semaphores.POLE_ITEMS or Semaphores.helperStates(int(face), 0.0) is None:
            return PlacementOffset.fail()
        target = _helperTarget(pos, clickPos, dimensionId)
        if target is None:
            return PlacementOffset.fail()
        states = dict(girderDefaultStates()) if itemName not in Semaphores.FENCES else {}
        return PlacementOffset.success(target, itemName, states=states)


def _unicode(value):
    return value.decode("utf-8") if isinstance(value, bytes) else value


SIGNAL_TARGETS = {Semaphores.SEMAPHORE}


class RailwaysSignalDisplaySource(SingleLineDisplaySource):

    ID = Semaphores.SIGNAL_SOURCE_ID
    PASSIVE_REFRESH_TICKS = Semaphores.SOURCE_REFRESH_TICKS

    def getName(self):
        return _unicode(Semaphores.TEXTS["display_source.track_signal_source"])

    def provideLine(self, ctx, stats):
        state = _signalState(ctx.sourcePos(), ctx.dimensionId) or Semaphores.INVALID
        return _unicode(Semaphores.sourceText(state, ctx.targetBlockName() in SIGNAL_TARGETS))

    def allowsLabeling(self, ctx):
        return ctx.targetBlockName() not in SIGNAL_TARGETS


class RailwaysSemaphoreDisplayTarget(DisplayTarget):

    ID = Semaphores.SEMAPHORE_TARGET_ID

    def acceptText(self, line, text, ctx):
        entity = ctx.targetEntity()
        if entity is None or entity.getComponent(COMPONENT) is None:
            return
        sourceIsSignal = ctx.sourceBlockName() == Semaphores.SIGNAL_BLOCK
        if sourceIsSignal:
            signalPos = tuple(int(v) for v in ctx.sourcePos())
            state = _signalState(signalPos, ctx.dimensionId) or Semaphores.INVALID
        else:
            signalPos = None
            state = Semaphores.parseState(text[0] if text else "")
        state, ticks, distant = Semaphores.overrideFrom(sourceIsSignal, line, state)
        applyOverride(entity, state, ticks, distant, signalPos)

    def provideStats(self, ctx):
        return DisplayTargetStats(Semaphores.TARGET_ROWS, Semaphores.TARGET_COLUMNS, self)

    def getLineOptionText(self, line):
        return _unicode(Semaphores.lineOptionText(line))
