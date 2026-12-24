# -*- coding: utf-8 -*-

import math

from ..CreateSDK.ContraptionSeats import addKeepSeatedType
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.RemoteControl import MANAGER, seatRidersOf
from ..CreateSDK.ServerInteractions import _registerHandler
from ..CreateSDK.Wrenching import mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..QuModLibs.Systems.Loader.Server import LoaderSystem
from ..Shared import Conductors, ConductorSpy, RemoteControl, Whistles
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()
COLOR_KEY = "railways:color"
_NO_RIDE = "-1"
TARGET_KEY = "railways:target"
EVENT_WATCH_PLAYERS = "railways:watch_players"
EVENT_WATCH_BLOCK = "railways:watch_block"
AI_INTERVAL = 2
SEARCH_INTERVAL = 20
SEARCH_STEP = (len(Conductors.SEARCH_OFFSETS) * AI_INTERVAL + SEARCH_INTERVAL - 1) // SEARCH_INTERVAL
SWEEP_INTERVAL = 200
FACE_REFRESH = 20
SYSTEM_PRIORITY = 545
_CREATIVE = 1
PLAYER_EYE_HEIGHT = 1.62
_NO_SUCH_ENTITY = "0"
JOB_ITEMS = {Conductors.JOB_REMOTE_CONTROL: RemoteControl.LINK_ITEM, Conductors.JOB_SPY: ConductorSpy.GOGGLES}
_conductors = {}
_tick = [0]
_phase = [0]


def registerConductors(ctx):
    _registerHandler(0, _isCapOnCasing, _spawnFromCap, True)
    listenServerEvent("AddEntityServerEvent", _onAdded)
    listenServerEvent("EntityRemoveEvent", _onRemoved)
    listenServerEvent("PlayerDoInteractServerEvent", _onInteract)
    listenServerEvent("DamageEvent", _onDamage)
    listenServerEvent("MobDieEvent", _onDie)
    _registerSystem()
    if addKeepSeatedType:
        addKeepSeatedType(Conductors.CONDUCTOR)
    for entityId in serverApi.GetEngineActor() or {}:
        _track(entityId)


def _isCapOnCasing(ctx):
    return ctx.blockName == Conductors.ANDESITE_CASING and Conductors.capColor(ctx.handItemName or "") is not None


def blockUnderClick(ctx):
    if not ctx.deployer and _dimension(ctx.playerId) != ctx.dimensionId:
        return None
    return _blockName(tuple(int(v) for v in ctx.blockPos), ctx.dimensionId)


def _spawnFromCap(ctx):
    color = Conductors.capColor(ctx.handItemName or "")
    if color is None or blockUnderClick(ctx) != Conductors.ANDESITE_CASING:
        return None
    if not ctx.deployer and not mayBuild(serverApi, ctx.playerId):
        return None
    pos, dimensionId = tuple(int(v) for v in ctx.blockPos), ctx.dimensionId
    entityId = spawn(pos, dimensionId, color, ctx.handItem)
    if entityId is None:
        return None
    if not compFactory.CreateBlockInfo(levelId).SetBlockNew(pos, {"name": "minecraft:air", "aux": 0}, 0, dimensionId):
        LoaderSystem.getSystem().DestroyEntity(entityId)
        return None
    if ctx.deployer:
        if ctx.deployerConsume is not None:
            ctx.deployerConsume(1)
    else:
        takeHeld(ctx.playerId)
    return True


def spawn(pos, dimensionId, color, capItem=None):
    entityId = LoaderSystem.getSystem().CreateEngineEntityByTypeStr(
        Conductors.CONDUCTOR, (pos[0] + 0.5, pos[1], pos[2] + 0.5), (0, 0), dimensionId)
    if not entityId:
        return None
    compFactory.CreateEntityDefinitions(entityId).SetVariant(int(color))
    extra = compFactory.CreateExtraData(entityId)
    extra.SetExtraData(COLOR_KEY, int(color))
    extra.SetExtraData(TARGET_KEY, list(pos))
    cap = Conductors.packCap(capItem)
    if cap is not None:
        extra.SetExtraData(Conductors.CAP_KEY, cap)
    _track(entityId, fresh=True)
    return entityId


def takeHeld(playerId):
    if compFactory.CreateGame(levelId).GetPlayerGameType(playerId) != _CREATIVE:
        _shrinkHeld(playerId)


def _shrinkHeld(playerId):
    itemComp = compFactory.CreateItem(playerId)
    slot = itemComp.GetSelectSlotId()
    item = itemComp.GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.INVENTORY, slot)
    if item and item.get("count", 0) > 0:
        itemComp.SetInvItemNum(slot, int(item["count"]) - 1)


def _track(entityId, fresh=False):
    if compFactory.CreateEngineType(entityId).GetEngineTypeStr() != Conductors.CONDUCTOR:
        return
    _phase[0] = (_phase[0] + 1) % AI_INTERVAL
    _conductors[entityId] = {
        "phase": _phase[0], "lookedAt": False, "watching": None, "job": None,
        "color": None,
        "target": None, "targetRead": False,
        "cursor": 0, "wholeSearch": fresh,
        "faced": None,
    }


def trackedConductors():
    return list(_conductors)


def jobOf(entityId):
    state = _conductors.get(entityId)
    if state is not None and state.get("job") is not None:
        return state["job"]
    value = compFactory.CreateEntityDefinitions(entityId).GetMarkVariant()
    job = value if isinstance(value, int) and 0 <= value < Conductors.JOBS else Conductors.JOB_REDSTONE_OPERATOR
    if state is not None:
        state["job"] = job
    return job


def setJob(entityId, job):
    compFactory.CreateEntityDefinitions(entityId).SetMarkVariant(int(job))
    state = _conductors.get(entityId)
    if state is None:
        return
    state["job"] = int(job)
    if job != Conductors.JOB_REDSTONE_OPERATOR:
        state["lookedAt"] = False
        _watch(entityId, state, None, None, _tick[0])
    else:
        state["wholeSearch"] = True


def _onAdded(args):
    if args.get("engineTypeStr") == Conductors.CONDUCTOR and args.get("id") not in _conductors:
        _track(args.get("id"))


def _onRemoved(args):
    _conductors.pop(args.get("id"), None)


def _registerSystem():
    @registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)
    class RailwaysConductorSystem(System):
        requiredComponents = []

        def update(self, dt=0):
            _tick[0] += 1
            if _tick[0] % SWEEP_INTERVAL == 0:
                _sweep()
            players = _Players()
            for entityId, state in list(_conductors.items()):
                if state["phase"] == _tick[0] % AI_INTERVAL:
                    tickConductor(entityId, state, _tick[0], players)


def _sweep():
    game = compFactory.CreateGame(levelId)
    for entityId in list(_conductors):
        if not game.IsEntityAlive(entityId):
            _conductors.pop(entityId, None)


class _Players(object):

    def __init__(self):
        self._eyes = None
        self._views = {}
        self._helmets = {}

    def inDimension(self, dimensionId):
        if self._eyes is None:
            self._eyes = {}
            game = compFactory.CreateGame(levelId)
            spectator = serverApi.GetMinecraftEnum().GameType.Spectator
            for playerId in serverApi.GetPlayerList() or ():
                eye = compFactory.CreatePos(playerId).GetPos()
                if eye and game.GetPlayerGameType(playerId) != spectator:
                    self._eyes.setdefault(_dimension(playerId), []).append((playerId, tuple(eye)))
        return self._eyes.get(dimensionId, ())

    def viewOf(self, playerId):
        if playerId not in self._views:
            rot = compFactory.CreateRot(playerId).GetRot()
            self._views[playerId] = Conductors.viewVector(rot[0], rot[1]) if rot else None
        return self._views[playerId]

    def helmetOf(self, playerId):
        if playerId not in self._helmets:
            item = compFactory.CreateItem(playerId).GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.ARMOR, 0)
            self._helmets[playerId] = (item or {}).get("newItemName")
        return self._helmets[playerId]


def _pos(entityId):
    return compFactory.CreatePos(entityId).GetFootPos()


def _dimension(entityId):
    return compFactory.CreateDimension(entityId).GetEntityDimensionId()


def _blockName(pos, dimensionId):
    return (compFactory.CreateBlockInfo(levelId).GetBlockNew(tuple(pos), dimensionId) or {}).get("name")


def onClimbable(foot, dimensionId):
    return _blockName(tuple(int(math.floor(v)) for v in foot), dimensionId) in Conductors.CLIMBABLE


CLIP_EPSILON = 1e-3


def firstBlockHit(dimensionId, start, end):
    d = [end[i] - start[i] for i in range(3)]
    length = math.sqrt(sum(v * v for v in d))
    if length < 1e-6:
        return None
    direction = tuple(v / length for v in d)
    hits = serverApi.getEntitiesOrBlockFromRay(dimensionId, tuple(start), direction, int(math.ceil(length)) + 1, False,
                                               serverApi.GetMinecraftEnum().RayFilterType.OnlyBlocks) or []
    for hit in hits:
        if hit.get("type") == "Block":
            hitPos = hit.get("hitPos") or end
            if math.sqrt(sum((hitPos[i] - start[i]) ** 2 for i in range(3))) < length - CLIP_EPSILON:
                return tuple(int(v) for v in hit.get("pos")), tuple(hitPos)
            return None
    return None


def _eye(foot):
    return foot[0], foot[1] + Conductors.EYE_HEIGHT, foot[2]


def _sightTo(dimensionId, eye, blockPos):
    corner = tuple(float(v) for v in blockPos)
    hit = firstBlockHit(dimensionId, eye, corner)
    if hit is None:
        back = [eye[i] - corner[i] for i in range(3)]
        axis = max(range(3), key=lambda i: abs(back[i]))
        return {0: (5, 4), 1: (1, 0), 2: (3, 2)}[axis][0 if back[axis] > 0 else 1]
    return _faceOf(hit[1], blockPos) if hit[0] == tuple(blockPos) else None


def _target(entityId, state):
    if not state["targetRead"]:
        state["targetRead"] = True
        value = compFactory.CreateExtraData(entityId).GetExtraData(TARGET_KEY)
        state["target"] = tuple(int(v) for v in value) if isinstance(value, (list, tuple)) and len(value) == 3 else None
    return state["target"]


def _colorOf(entityId, state):
    if state["color"] is None:
        color = compFactory.CreateExtraData(entityId).GetExtraData(COLOR_KEY)
        state["color"] = int(color) if isinstance(color, int) else Conductors.DEFAULT_COLOR
    return state["color"]


def ponder(entityId, state, foot, dimensionId):
    target = _target(entityId, state)
    if target is not None and Conductors.canReach(target, foot) and _blockName(target, dimensionId) in Conductors.USABLE:
        state["wholeSearch"] = True
        return target
    offsets = Conductors.SEARCH_OFFSETS
    whole, state["wholeSearch"] = state["wholeSearch"], False
    start = 0 if whole else state["cursor"]
    stop = len(offsets) if whole else start + SEARCH_STEP
    eye = _eye(foot)
    footBlock = tuple(int(math.floor(v)) for v in foot)
    for offset in offsets[start:stop]:
        candidate = (footBlock[0] + offset[0], footBlock[1] + offset[1], footBlock[2] + offset[2])
        if _blockName(candidate, dimensionId) in Conductors.USABLE and _sightTo(dimensionId, eye, candidate) is not None:
            compFactory.CreateExtraData(entityId).SetExtraData(TARGET_KEY, list(candidate))
            state["target"], state["cursor"] = candidate, 0
            return candidate
    state["cursor"] = stop if stop < len(offsets) else 0
    return None


def _watch(entityId, state, target, foot, tick):
    watching = "block" if target is not None else "players"
    if state["watching"] != watching:
        state["watching"], state["faced"] = watching, None
        compFactory.CreateEntityEvent(entityId).TriggerCustomEvent(
            entityId, EVENT_WATCH_BLOCK if target is not None else EVENT_WATCH_PLAYERS)
    if target is None:
        return
    faced = state["faced"]
    if faced is not None and faced[:2] == (foot, target) and tick - faced[2] < FACE_REFRESH:
        return
    state["faced"] = (foot, target, tick)
    eye = _eye(foot)
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    yaw = math.degrees(math.atan2(-dx, dz))
    pitch = -math.degrees(math.atan2(dy, math.sqrt(dx * dx + dz * dz)))
    compFactory.CreateRot(entityId).SetRot((pitch, yaw))


def pauseWatching(entityId):
    state = _conductors.get(entityId)
    if state is not None:
        state["watching"] = "block"
    compFactory.CreateEntityEvent(entityId).TriggerCustomEvent(entityId, EVENT_WATCH_BLOCK)


def resumeWatching(entityId):
    state = _conductors.get(entityId)
    if state is not None:
        state["watching"] = "players"
    compFactory.CreateEntityEvent(entityId).TriggerCustomEvent(entityId, EVENT_WATCH_PLAYERS)


def _looksAt(entityId, state, foot, playerId, playerEye, players):
    dx, dy, dz = playerEye[0] - foot[0], playerEye[1] - PLAYER_EYE_HEIGHT - foot[1], playerEye[2] - foot[2]
    if dx * dx + dy * dy + dz * dz >= Conductors.LOOKED_AT_RANGE_SQ:
        return False
    view = players.viewOf(playerId)
    return view is not None and Conductors.isLookingAt(view, playerEye, _eye(foot)) \
        and Conductors.helmetAllows(players.helmetOf(playerId), _colorOf(entityId, state))


def lookedAt(entityId, state, foot, dimensionId, players):
    nearby = players.inDimension(dimensionId)
    looking = [playerId for playerId, playerEye in nearby if _looksAt(entityId, state, foot, playerId, playerEye, players)]
    if not looking:
        return False
    eye = _eye(foot)
    for playerId, playerEye in nearby:
        distanceSq = sum((eye[i] - playerEye[i]) ** 2 for i in range(3))
        if distanceSq <= Conductors.LINE_OF_SIGHT_RANGE ** 2 and firstBlockHit(dimensionId, playerEye, eye) is None:
            return playerId in looking
    return False


def press(entityId, target, foot, dimensionId):
    if target is None or not Conductors.canReach(target, foot):
        return False
    name = _blockName(target, dimensionId)
    if name not in Conductors.USABLE:
        return False
    face = _sightTo(dimensionId, _eye(foot), target)
    if face is None:
        return False
    if name in Conductors.SWITCHES:
        from .Switches import cycle

        return cycle(dimensionId, tuple(target))
    return compFactory.CreateGame(levelId).UseItemToPos(dict(Conductors.PRESS_ITEM), dimensionId, tuple(target),
                                                        face) is not None


def _faceOf(hitPos, blockPos):
    local = [hitPos[i] - blockPos[i] for i in range(3)]
    distances = [local[1], 1 - local[1], local[2], 1 - local[2], local[0], 1 - local[0]]
    return distances.index(min(distances))


def tickConductor(entityId, state, tick, players):
    if jobOf(entityId) != Conductors.JOB_REDSTONE_OPERATOR:
        return
    foot = _pos(entityId)
    if not foot:
        return
    foot = tuple(foot)
    dimensionId = _dimension(entityId)
    looked = lookedAt(entityId, state, foot, dimensionId, players)
    if looked and not state["lookedAt"]:
        press(entityId, _target(entityId, state), foot, dimensionId)
    state["lookedAt"] = looked
    _watch(entityId, state, ponder(entityId, state, foot, dimensionId), foot, tick)


def refreshScheduleFlag(entityId):
    extra = compFactory.CreateExtraData(entityId)
    holding = bool(Whistles.readSchedules(extra.GetExtraData(Whistles.SCHEDULES_KEY)))
    skin = Conductors.flagSkin(holding, extra.GetExtraData(COLOR_KEY))
    compFactory.CreateEntityEvent(entityId).TriggerCustomEvent(entityId, Conductors.FLAG_EVENT % skin)


def applyItem(entityId, itemName):
    health = compFactory.CreateAttr(entityId)
    attrs = serverApi.GetMinecraftEnum().AttrType
    action = Conductors.interaction(itemName, health.GetAttrValue(attrs.HEALTH), health.GetAttrMaxValue(attrs.HEALTH))
    if action is None:
        return False
    kind, value = action
    if kind == "dye":
        compFactory.CreateExtraData(entityId).SetExtraData(COLOR_KEY, int(value))
        state = _conductors.get(entityId)
        if state is not None:
            state["color"] = int(value)
        refreshScheduleFlag(entityId)
    else:
        health.SetAttrValue(attrs.HEALTH, health.GetAttrMaxValue(attrs.HEALTH))
    return True


def _onInteract(args):
    entityId, playerId = args.get("interactEntityId"), args.get("playerId")
    if entityId not in _conductors or not playerId or args.get("cancel"):
        return
    definitions = compFactory.CreateEntityDefinitions(entityId)
    if definitions.GetLeashHolder() == playerId:
        definitions.SetLeashHolder(_NO_SUCH_ENTITY)
        args["cancel"] = True
    elif applyItem(entityId, (args.get("itemDict") or {}).get("newItemName")):
        takeHeld(playerId)
        args["cancel"] = True


def ridingTrain(entityId):
    seatId = compFactory.CreateRide(entityId).GetEntityRider()
    if not seatId or seatId == _NO_RIDE:
        return False
    for train in list(MANAGER.trains.values()):
        for carriage in train.carriages:
            if entityId in (seatRidersOf(carriage) or {}).values():
                return True
    return False


def _onDamage(args):
    entityId = args.get("entityId")
    if entityId not in _conductors:
        return
    if ridingTrain(entityId):
        args["damage"] = 0.0
        args["knock"] = False
        return
    attacker = args.get("srcId")
    held = None
    if attacker and attacker != "-1":
        held = (compFactory.CreateItem(attacker).GetEntityItem(serverApi.GetMinecraftEnum().ItemPosType.CARRIED, 0)
                or {}).get("newItemName")
    args["damage"] = Conductors.hurtDamage(args.get("damage", 0.0), args.get("cause"), held)


def mobLoot():
    rules = compFactory.CreateGame(levelId).GetGameRulesInfoServer() or {}
    return bool((rules.get("option_info") or {}).get("mob_loot", True))


def _onDie(args):
    entityId = args.get("id")
    if entityId not in _conductors:
        return
    job = jobOf(entityId)
    _conductors.pop(entityId, None)
    foot = _pos(entityId)
    if not foot or not mobLoot():
        return
    variant = compFactory.CreateEntityDefinitions(entityId).GetVariant()
    color = int(variant) if isinstance(variant, int) and 0 <= variant < len(Conductors.CAPS) else Conductors.DEFAULT_COLOR
    drops = [Conductors.unpackCap(compFactory.CreateExtraData(entityId).GetExtraData(Conductors.CAP_KEY), color)]
    if job in JOB_ITEMS:
        drops.append({"newItemName": JOB_ITEMS[job], "newAuxValue": 0, "count": 1})
    dimensionId = _dimension(entityId)
    for item in drops:
        LoaderSystem.getSystem().CreateEngineItemEntity(item, dimensionId, (foot[0], foot[1] + 0.5, foot[2]))
