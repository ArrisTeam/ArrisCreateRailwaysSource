# -*- coding: utf-8 -*-

from ..CreateSDK.DisplayLinks import DisplayTarget, DisplayTargetStats, SingleLineDisplaySource
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Placements import PlacementRules
from ..CreateSDK.ServerWorldAccess import ServerWorld
from ..CreateSDK.SwitchHints import MODE_ANY, rpcEndpoint
from ..QuModLibs.Server import AllowCall, Call, InjectHttpPlayerId, levelId, serverApi
from ..Shared import Semaphores
from ..Shared.SemaphoreEcs import COMPONENT, registerBlocks, replaceMountedTile
from .Configs import option

compFactory = serverApi.GetEngineCompFactory()
SIGNAL_COMPONENT = "SignalComponent"
SYSTEM_PRIORITY = 545
_links = {}
_overrides = {}
_tick = [0]


def registerSemaphores(ctx):
    registerBlocks(ctx.ext)
    _registerSystem()
    type("RailwaysSemaphorePlacement_semaphore", (RailwaysSemaphorePlacement,), {"BLOCK_ID": Semaphores.SEMAPHORE})
    if ctx.hasCapability("display_targets"):
        ctx.ext.display.registerTarget(Semaphores.SEMAPHORE_TARGET_ID, RailwaysSemaphoreDisplayTarget())
        ctx.ext.display.attachTarget(Semaphores.SEMAPHORE, Semaphores.SEMAPHORE_TARGET_ID)
    if ctx.hasCapability("display_sources"):
        ctx.ext.display.registerSource(Semaphores.SIGNAL_SOURCE_ID, RailwaysSignalDisplaySource())
        ctx.ext.display.attachSource(Semaphores.SIGNAL_BLOCK, Semaphores.SIGNAL_SOURCE_ID)
    if replaceMountedTile(ctx):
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
            if override[2] is not None:
                override[1] = _signalState(override[2], entity.dimensionId) or override[1]
            _show(comp, override[1], override[3])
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
    if comp is None or comp.spread == int(bool(comp.upsideDown)):
        return
    pos, dimensionId = tuple(int(v) for v in entity.blockPos), entity.dimensionId
    blockState = compFactory.CreateBlockState(levelId)
    value = bool(comp.upsideDown)
    comp.spread = int(value)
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


@rpcEndpoint(modes=MODE_ANY, rate=2, channel=(AllowCall, InjectHttpPlayerId))
def RailwaysSemaphoreRules(playerId):
    Call(playerId, "RailwaysSemaphoreRulesReply", bool(option("simplifiedPlacement")))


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
