# -*- coding: utf-8 -*-

from ..ArrisKit.Server.Cooldown import checkCooldown
from ..ArrisKit.Server.WorldFx import playWorldSound
from ..CreateSDK.BlockFx import playBlockDestroyEffect
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Replaceable import VANILLA_REPLACEABLE_BLOCKS
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown as wrenchCooldown
from ..CreateSDK.ServerRedstone import registerHandler
from ..CreateSDK.ServerWorldAccess import ServerWorld
from ..CreateSDK.Wrenching import _playWrenchRemoveSound, _playWrenchRotateSound, mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import SmokeStacks
from ..Shared.SmokeStackEcs import COMPONENT, hideMountedFan, registerBlocks
from . import ChunkWarmup, NeighborSignal
from .EventListen import listenServerEvent
from .HandSwing import NO_SWING

compFactory = serverApi.GetEngineCompFactory()
CARDINAL = SmokeStacks.STATE_CARDINAL
WRENCH = SmokeStacks.WRENCH
AIR = {"name": "minecraft:air", "aux": 0}
_CREATIVE = 1
USE_COOLDOWN = 0.2
GROW_SOUND, HIT_SOUND = "note.xylophone", "hit.netherite"
SYSTEM_PRIORITY = 540
WRENCH_PRIORITY = 60
WRENCH_REMOVE = "wrench_remove"
CHECK_TICKS = 20
_tall = {}
_tick = [0]


def registerSmokeStacks(ctx):
    registerBlocks(ctx.ext)
    _registerSystem()
    NeighborSignal.connect(ctx)
    ChunkWarmup.clear()
    if ctx.hasCapability("redstone_signals"):
        for name in sorted(SmokeStacks.TOGGLEABLE):
            ctx.ext.redstone.registerConsumerBlock(name)
    _registerHandler(WRENCH_PRIORITY, _isWrench, _wrench)
    _registerHandler(0, _isStackUse, _onUse, True)
    _registerMovement(ctx)
    if ctx.hasCapability("deployer_placed_block"):
        for name in sorted(SmokeStacks.TOGGLEABLE):
            ctx.ext.deployers.registerPlacedBlock(name, _deployerPlaced)
    smoking = sorted(SmokeStacks.SMOKING)
    if ctx.hasCapability("contraption_mounted_visuals"):
        ctx.ext.contraptions.registerMountedVisualData(sorted(SmokeStacks.SMOKING | {SmokeStacks.DIESEL}), describe)
    if ctx.hasCapability("contraption_actors"):
        ctx.ext.contraptions.registerActor(smoking, RailwaysSmokeStackActor())
    hideMountedFan(ctx, "contraption_actors")
    listenServerEvent("BlockNeighborChangedServerEvent", _onNeighborChanged)
    registerHandler("BlockStrengthChangedServerEvent")(_onStrengthChanged)
    listenServerEvent("EntityPlaceBlockAfterServerEvent", _onPlaced)
    listenServerEvent("BlockRemoveServerEvent", _onRemoved)


def _registerSystem():
    @registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)
    class RailwaysSmokeStackSystem(System):
        requiredComponents = [COMPONENT]

        def onEntityAdded(self, entity):
            super(RailwaysSmokeStackSystem, self).onEntityAdded(entity)
            pos = tuple(entity.blockPos)
            _syncEntity(pos, entity.dimensionId)
            if (entity.dimensionId, pos) in _tall:
                _tall[(entity.dimensionId, pos)] = _tick[0] + 1

        def update(self, dt=0):
            checkTall()


def checkTall():
    _tick[0] += 1
    for key in [key for key, due in _tall.items() if due <= _tick[0]]:
        del _tall[key]
        _syncEntity(key[1], key[0])


def _registerMovement(ctx):
    if not ctx.hasCapability("contraption_movement_checks"):
        return
    names = sorted(SmokeStacks.VARIABLE_STACKS)
    ctx.ext.contraptions.registerMovementChecks(names, attached=standsOnBelow)
    if ctx.hasCapability("brittle_blocks"):
        for name in names:
            ctx.ext.registerBrittleBlock(name)


def standsOnBelow(cell):
    return True if cell.blockName in SmokeStacks.VARIABLE_STACKS and cell.direction == "down" else None


def describe(pos, dimensionId):
    comp = _comp(tuple(int(v) for v in pos), dimensionId)
    if comp is None:
        return None
    return {"color": int(comp.color), "soul": bool(comp.soul), "height": int(comp.height)}


class RailwaysSmokeStackActor(object):

    def mustTickWhileDisabled(self):
        return True

    def tick(self, ctx):
        state = {"kind": ctx.kind, "disabled": bool(ctx.disabled)}
        if ctx.data.get("railwaysSmoke") != state:
            ctx.data["railwaysSmoke"] = state
            ctx.sync(state)


def _block(pos, dimensionId):
    return compFactory.CreateBlockInfo(levelId).GetBlockNew(pos, dimensionId) or {}


def _states(pos, dimensionId):
    return compFactory.CreateBlockState(levelId).GetBlockStates(pos, dimensionId) or {}


def _setStates(pos, dimensionId, states):
    compFactory.CreateBlockState(levelId).SetBlockStates(pos, states, dimensionId)
    ChunkWarmup.wrote(pos, dimensionId)


def _comp(pos, dimensionId):
    entity = ServerWorld().getEntityByPos(pos, dimensionId)
    return entity.getComponent(COMPONENT) if entity is not None else None


def _set(comp, field, value):
    if comp is not None and getattr(comp, field) != value:
        setattr(comp, field, value)


def _replaceable(name):
    return not name or name in VANILLA_REPLACEABLE_BLOCKS


def _above(pos, count):
    return (pos[0], pos[1] + count, pos[2])


def _root(pos, dimensionId, blockName):
    found = SmokeStacks.info(blockName)
    if found is None or not found[2]:
        return pos, blockName
    for depth in range(1, SmokeStacks.MAX_GROWTH + 2):
        below = _above(pos, -depth)
        name = _block(below, dimensionId).get("name")
        info = SmokeStacks.info(name)
        if info is None or info[0] != found[0]:
            return None, None
        if not info[2]:
            return below, name
    return None, None


def _syncEntity(pos, dimensionId):
    _tall.pop((dimensionId, pos), None)
    comp = _comp(pos, dimensionId)
    if comp is None:
        return
    states = _states(pos, dimensionId)
    _set(comp, "enabled", bool(states.get(SmokeStacks.STATE_ENABLED, True)))
    if "minecraft:block_face" in states:
        _set(comp, "facing", SmokeStacks.faceIndex(states["minecraft:block_face"]))
    found = SmokeStacks.info(_block(pos, dimensionId).get("name"))
    if found is None or found[2]:
        _set(comp, "height", 0)
        return
    above = []
    for count in range(1, 13):
        cell = _above(pos, count)
        info = SmokeStacks.info(_block(cell, dimensionId).get("name"))
        if info is None or not info[2] or info[0] != found[0]:
            break
        above.append(_states(cell, dimensionId).get(SmokeStacks.STATE_PART))
    part = states.get(SmokeStacks.STATE_PART)
    _set(comp, "height", SmokeStacks.stackHeight(part, above))
    if part == SmokeStacks.SEGMENT:
        _tall[(dimensionId, pos)] = _tick[0] + CHECK_TICKS


def _syncRoot(pos, dimensionId):
    rootPos, _ = _root(pos, dimensionId, _block(pos, dimensionId).get("name"))
    if rootPos is not None:
        _syncEntity(rootPos, dimensionId)


def _isStackUse(ctx):
    return ctx.blockName in SmokeStacks.ALL


def _onUse(ctx):
    pos, dimensionId = tuple(int(v) for v in ctx.blockPos), ctx.dimensionId
    rootPos, root = _root(pos, dimensionId, ctx.blockName)
    if rootPos is None:
        return None
    item = ctx.handItemName or ""
    if item == WRENCH or (ctx.sneaking and item):
        return None
    if ctx.deployer and ctx.blockName in SmokeStacks.BASES and SmokeStacks.sameVariant(item, SmokeStacks.info(root)[0]):
        return True
    if not ctx.deployer and not checkCooldown(ctx.playerId, ("railways_smokestack", dimensionId) + rootPos, USE_COOLDOWN):
        return True
    if root == SmokeStacks.DIESEL:
        _toggle(rootPos, dimensionId)
        return True
    if ctx.sneaking:
        _setSmoke(rootPos, dimensionId, -1, False)
        return True
    if root in SmokeStacks.BASES and item == SmokeStacks.itemOf(root):
        grow(rootPos, dimensionId, root)
        return True
    if item in SmokeStacks.DYES:
        _setSmoke(rootPos, dimensionId, SmokeStacks.DYES[item], False)
        _consume(ctx)
        return True
    if item in SmokeStacks.SOUL_BLOCKS:
        _setSmoke(rootPos, dimensionId, -1, True)
        _consume(ctx)
        return True
    _toggle(rootPos, dimensionId)
    return True


def _setSmoke(pos, dimensionId, color, soul):
    comp = _comp(pos, dimensionId)
    _set(comp, "color", color)
    _set(comp, "soul", soul)


def _consume(ctx):
    if ctx.deployer:
        ctx.deployerConsume(1)
        return
    if compFactory.CreateGame(levelId).GetPlayerGameType(ctx.playerId) == _CREATIVE:
        return
    count = int((ctx.handItem or {}).get("count", 1))
    compFactory.CreateItem(ctx.playerId).SetInvItemNum(ctx.selectSlot, max(count - 1, 0))


def _toggle(pos, dimensionId):
    enabled = not bool(_states(pos, dimensionId).get(SmokeStacks.STATE_ENABLED, True))
    _setStates(pos, dimensionId, {SmokeStacks.STATE_ENABLED: enabled})
    _set(_comp(pos, dimensionId), "enabled", enabled)


def grow(pos, dimensionId, base):
    variant, style, _ = SmokeStacks.info(base)
    baseStates = _states(pos, dimensionId)
    column = []
    for count in range(1, SmokeStacks.MAX_GROWTH + 1):
        cell = _above(pos, count)
        name = _block(cell, dimensionId).get("name")
        part = _states(cell, dimensionId).get(SmokeStacks.STATE_PART) if SmokeStacks.info(name) else None
        column.append((name, part, _replaceable(name)))
    plan = SmokeStacks.growPlan(baseStates.get(SmokeStacks.STATE_PART), variant, column)
    if plan is None:
        return False
    action, index = plan
    if action == "base":
        where = pos
        _setStates(pos, dimensionId, {SmokeStacks.STATE_PART: SmokeStacks.DOUBLE})
    elif action == "double":
        where = _above(pos, index + 1)
        _setStates(where, dimensionId, {SmokeStacks.STATE_PART: SmokeStacks.DOUBLE})
    else:
        where = _above(pos, index + 1)
        extension = SmokeStacks.extensionName(variant, style)
        states = {SmokeStacks.STATE_PART: SmokeStacks.partsOf(variant)[0]}
        if CARDINAL in baseStates:
            states[CARDINAL] = baseStates[CARDINAL]
        aux = compFactory.CreateBlockState(levelId).GetBlockAuxValueFromStates(extension, states)
        compFactory.CreateBlockInfo(levelId).SetBlockNew(where, {"name": extension, "aux": int(aux or 0)}, 0, dimensionId)
        _setStates(_above(where, -1), dimensionId, {SmokeStacks.STATE_PART: SmokeStacks.SEGMENT})
    pitch = SmokeStacks.growPitch(action, index)
    center = (where[0] + 0.5, where[1] + 0.5, where[2] + 0.5)
    playWorldSound(GROW_SOUND, center, dimensionId, 0.25, pitch)
    playWorldSound(HIT_SOUND, center, dimensionId, 1.0, pitch)
    _syncEntity(pos, dimensionId)
    return True


def _isWrench(ctx):
    return ctx.handItemName == WRENCH and ctx.blockName in SmokeStacks.ALL


def _wrench(ctx):
    if not mayBuild(serverApi, ctx.playerId):
        return None
    pos, dimensionId = tuple(int(v) for v in ctx.blockPos), ctx.dimensionId
    if ctx.sneaking:
        return _wrenchTakeDown(ctx, pos, dimensionId)
    rootPos, root = _root(pos, dimensionId, ctx.blockName)
    if rootPos is None or not checkCooldown(ctx.playerId, ("railways_smokestack", dimensionId) + rootPos, USE_COOLDOWN):
        return NO_SWING
    turned = SmokeStacks.wrenched(root, _states(rootPos, dimensionId), int(ctx.clickedFace))
    if turned is None:
        return True
    _setStates(rootPos, dimensionId, turned)
    if CARDINAL in turned:
        _turnExtensions(rootPos, dimensionId, root, turned)
    _syncEntity(rootPos, dimensionId)
    _playWrenchRotateSound(rootPos, dimensionId=dimensionId)
    return True


def _turnExtensions(pos, dimensionId, root, turned):
    found = SmokeStacks.info(root)
    for count in range(1, SmokeStacks.MAX_GROWTH + 1):
        cell = _above(pos, count)
        info = SmokeStacks.info(_block(cell, dimensionId).get("name"))
        if found is None or info is None or not info[2] or info[0] != found[0]:
            return
        _setStates(cell, dimensionId, turned)


def _wrenchTakeDown(ctx, pos, dimensionId):
    found = SmokeStacks.info(ctx.blockName)
    part = _states(pos, dimensionId).get(SmokeStacks.STATE_PART)
    shrinks = SmokeStacks.wrenchShrinks(ctx.blockName, part, float(ctx.clickY))
    if found is None or not (shrinks or found[2]):
        return None
    if not wrenchCooldown(ctx.playerId, WRENCH_REMOVE):
        return NO_SWING
    if shrinks:
        _setStates(pos, dimensionId, {SmokeStacks.STATE_PART: SmokeStacks.SINGLE})
        _removeAbove(pos, dimensionId, found[0])
        _syncRoot(pos, dimensionId)
    else:
        playBlockDestroyEffect(pos, ctx.blockName, 0, dimensionId)
        compFactory.CreateBlockInfo(levelId).SetBlockNew(pos, AIR, 0, dimensionId)
    _playWrenchRemoveSound(pos, dimensionId=dimensionId)
    return True


def _removeAbove(pos, dimensionId, variant):
    above = _above(pos, 1)
    info = SmokeStacks.info(_block(above, dimensionId).get("name"))
    if info is not None and info[2] and info[0] == variant:
        compFactory.CreateBlockInfo(levelId).SetBlockNew(above, AIR, 0, dimensionId)


def refreshPowered(pos, dimensionId, powered=None, sure=False):
    if _block(pos, dimensionId).get("name") not in SmokeStacks.TOGGLEABLE:
        return False
    if powered is None:
        powered = NeighborSignal.hasSignal(pos, dimensionId)
    if bool(_states(pos, dimensionId).get(SmokeStacks.STATE_POWERED)) == powered:
        return False
    if not (powered or sure) and ChunkWarmup.deferred(pos, dimensionId, _settlePower):
        return False
    _setStates(pos, dimensionId, {SmokeStacks.STATE_POWERED: powered, SmokeStacks.STATE_ENABLED: not powered})
    _set(_comp(pos, dimensionId), "enabled", not powered)
    return True


def _settlePower(pos, dimensionId):
    if _block(pos, dimensionId).get("name") in SmokeStacks.TOGGLEABLE and not ChunkWarmup.waiting(pos, dimensionId, _settlePower):
        refreshPowered(pos, dimensionId, sure=True)


def _onNeighborChanged(args):
    if args.get("blockName") not in SmokeStacks.TOGGLEABLE:
        return
    pos, dimensionId, sure = (args["posX"], args["posY"], args["posZ"]), args["dimensionId"], ChunkWarmup.certain(args)
    if refreshPowered(pos, dimensionId, sure=sure) and sure:
        ChunkWarmup.followed(pos, dimensionId)


def _onStrengthChanged(args):
    if args.get("blockName") not in SmokeStacks.TOGGLEABLE:
        return
    pos, dimensionId = (args["posX"], args["posY"], args["posZ"]), args["dimensionId"]
    powered = int(args.get("newStrength", 0)) > 0
    lost = not powered and int(args.get("oldStrength", 1)) > 0
    if ChunkWarmup.blinking(pos, dimensionId):
        return
    if (powered or lost) and bool(_states(pos, dimensionId).get(SmokeStacks.STATE_POWERED)) == powered:
        return
    said = None if NeighborSignal.seesWireShape() else powered
    if not refreshPowered(pos, dimensionId, said, lost) and (powered or lost):
        judge = ChunkWarmup.unseen if powered else ChunkWarmup.blinked
        judge([pos], dimensionId, refreshPowered, _settlePower)


def _onPlaced(args):
    if args.get("fullName") not in SmokeStacks.TOGGLEABLE:
        return
    pos = (int(args["x"]), int(args["y"]), int(args["z"]))
    refreshPowered(pos, args["dimensionId"])
    _syncEntity(pos, args["dimensionId"])


def _deployerPlaced(ctx):
    pos, dimensionId = tuple(ctx.pos), ctx.dimensionId
    states = _states(pos, dimensionId)
    facing = dict((key, value) for key, value in SmokeStacks.deployerStates(ctx.blockName, ctx.face).items() if key in states)
    if facing:
        _setStates(pos, dimensionId, facing)
    refreshPowered(pos, dimensionId)
    _syncEntity(pos, dimensionId)


def _onRemoved(args):
    found = SmokeStacks.info(args.get("fullName"))
    if found is None:
        return
    pos = (int(args["x"]), int(args["y"]), int(args["z"]))
    dimensionId = args.get("dimension", args.get("dimensionId", 0))
    compFactory.CreateGame(levelId).AddTimer(0.0, _settleRemoved, pos, dimensionId, found[0])


def _settleRemoved(pos, dimensionId, variant):
    if SmokeStacks.sameVariant(_block(pos, dimensionId).get("name"), variant):
        return
    _removeAbove(pos, dimensionId, variant)
    below = _above(pos, -1)
    if SmokeStacks.sameVariant(_block(below, dimensionId).get("name"), variant):
        if _states(below, dimensionId).get(SmokeStacks.STATE_PART) == SmokeStacks.SEGMENT:
            _setStates(below, dimensionId, {SmokeStacks.STATE_PART: SmokeStacks.DOUBLE})
        _syncRoot(below, dimensionId)
