# -*- coding: utf-8 -*-

from ..ArrisKit.Server.Cooldown import checkCooldown
from ..ArrisKit.Server.WorldFx import playWorldSound
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Replaceable import VANILLA_REPLACEABLE_BLOCKS
from ..CreateSDK.ServerInteractions import _registerHandler
from ..CreateSDK.ServerWorldAccess import ServerWorld
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import SmokeStacks
from ..Shared.SmokeStackEcs import COMPONENT, registerBlocks
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()
CARDINAL = "minecraft:cardinal_direction"
WRENCH = "create:wrench"
FACES = ("down", "up", "north", "south", "west", "east")
_OFFSETS = ((0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))
_CREATIVE = 1
USE_COOLDOWN = 0.2
GROW_SOUND, HIT_SOUND = "note.xylophone", "hit.netherite"
SYSTEM_PRIORITY = 540
_redstone = [None]


def registerSmokeStacks(ctx):
    registerBlocks(ctx.ext)
    _registerSystem()
    if ctx.hasCapability("redstone_signals"):
        _redstone[0] = ctx.ext.redstone
        for name in sorted(SmokeStacks.TOGGLEABLE):
            ctx.ext.redstone.registerConsumerBlock(name)
    _registerHandler(0, _isStackUse, _onUse)
    smoking = sorted(SmokeStacks.SMOKING)
    if ctx.hasCapability("contraption_mounted_visuals"):
        ctx.ext.contraptions.registerMountedVisualData(sorted(SmokeStacks.SMOKING | {SmokeStacks.DIESEL}), describe)
    if ctx.hasCapability("contraption_actors"):
        ctx.ext.contraptions.registerActor(smoking, RailwaysSmokeStackActor())
    listenServerEvent("BlockNeighborChangedServerEvent", _onNeighborChanged)
    listenServerEvent("BlockStrengthChangedServerEvent", _onStrengthChanged)
    listenServerEvent("EntityPlaceBlockAfterServerEvent", _onPlaced)
    listenServerEvent("BlockRemoveServerEvent", _onRemoved)


def _registerSystem():
    @registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)
    class RailwaysSmokeStackSystem(System):
        requiredComponents = [COMPONENT]

        def onEntityAdded(self, entity):
            super(RailwaysSmokeStackSystem, self).onEntityAdded(entity)
            _syncEntity(tuple(entity.blockPos), entity.dimensionId)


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
    return compFactory.CreateBlockState(levelId).SetBlockStates(pos, states, dimensionId)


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
    _set(comp, "height", SmokeStacks.stackHeight(states.get(SmokeStacks.STATE_PART), above))


def _syncRoot(pos, dimensionId):
    rootPos, _ = _root(pos, dimensionId, _block(pos, dimensionId).get("name"))
    if rootPos is not None:
        _syncEntity(rootPos, dimensionId)


def _isStackUse(ctx):
    return not ctx.deployer and ctx.blockName in SmokeStacks.ALL


def _onUse(ctx):
    pos, dimensionId = tuple(int(v) for v in ctx.blockPos), ctx.dimensionId
    rootPos, root = _root(pos, dimensionId, ctx.blockName)
    if rootPos is None:
        return None
    item = ctx.handItemName or ""
    if item == WRENCH or (ctx.sneaking and item):
        return None
    if not checkCooldown(ctx.playerId, ("railways_smokestack", dimensionId) + rootPos, USE_COOLDOWN):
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


def _hasSignal(pos, dimensionId):
    redstone = _redstone[0]
    for face, offset in zip(FACES, _OFFSETS):
        if redstone is not None:
            if redstone.inputFrom(pos, dimensionId, face) > 0:
                return True
        elif compFactory.CreateRedStone(levelId).GetStrength(
                (pos[0] + offset[0], pos[1] + offset[1], pos[2] + offset[2]), dimensionId) > 0:
            return True
    return False


def refreshPowered(pos, dimensionId, powered=None):
    if _block(pos, dimensionId).get("name") not in SmokeStacks.TOGGLEABLE:
        return False
    if powered is None:
        powered = _hasSignal(pos, dimensionId)
    states = _states(pos, dimensionId)
    if bool(states.get(SmokeStacks.STATE_POWERED)) == powered:
        return False
    _setStates(pos, dimensionId, {SmokeStacks.STATE_POWERED: powered, SmokeStacks.STATE_ENABLED: not powered})
    _set(_comp(pos, dimensionId), "enabled", not powered)
    return True


def _onNeighborChanged(args):
    if args.get("blockName") in SmokeStacks.TOGGLEABLE:
        refreshPowered((args["posX"], args["posY"], args["posZ"]), args["dimensionId"])


def _onStrengthChanged(args):
    if args.get("blockName") in SmokeStacks.TOGGLEABLE:
        refreshPowered((args["posX"], args["posY"], args["posZ"]), args["dimensionId"], int(args.get("newStrength", 0)) > 0)


def _onPlaced(args):
    if args.get("fullName") not in SmokeStacks.TOGGLEABLE:
        return
    pos = (int(args["x"]), int(args["y"]), int(args["z"]))
    refreshPowered(pos, args["dimensionId"])
    _syncEntity(pos, args["dimensionId"])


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
    above = _above(pos, 1)
    info = SmokeStacks.info(_block(above, dimensionId).get("name"))
    if info is not None and info[2] and info[0] == variant:
        compFactory.CreateBlockInfo(levelId).SetBlockNew(above, {"name": "minecraft:air", "aux": 0}, 0, dimensionId)
    below = _above(pos, -1)
    if SmokeStacks.sameVariant(_block(below, dimensionId).get("name"), variant):
        if _states(below, dimensionId).get(SmokeStacks.STATE_PART) == SmokeStacks.SEGMENT:
            _setStates(below, dimensionId, {SmokeStacks.STATE_PART: SmokeStacks.DOUBLE})
        _syncRoot(below, dimensionId)
