# -*- coding: utf-8 -*-

from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Handcars import hasTag
from ..CreateSDK.ShadowRealm import MANAGER, Train, _probeAt, _tip, getShapeAt, isShifting
from ..CreateSDK.ShadowRealm import apply as relocate
from ..CreateSDK.TrainRelocation import tryToParkNearby
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Commands, Handcars, ShadowRealm
from .Commands import addHandler, trainsNamed
from .EventListen import listenServerEvent
from .HandSwing import swing

compFactory = serverApi.GetEngineCompFactory()
PARK_DISTANCE = 1.25
SYSTEM_PRIORITY = 549
WATCH_TICKS = 5
_pending = {}
_armed = set()
_canSaveNow = [False]


def registerShadowRealm(ctx):
    _canSaveNow[0] = ctx.hasCapability("railway_save_now")
    addHandler(Commands.SHADOW_REALM, command)
    listenServerEvent("ServerItemUseOnEvent", _onItemUseOn)
    listenServerEvent("DelServerPlayerEvent", _onPlayerLeft)
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysShadowRealmSystem)


def _store():
    return ShadowRealm.readStore(compFactory.CreateExtraData(levelId).GetExtraData(ShadowRealm.STORE_KEY))


def _save(store):
    return bool(compFactory.CreateExtraData(levelId).SetExtraData(ShadowRealm.STORE_KEY, ShadowRealm.writeStore(store), True))


def _saveRailway():
    if _canSaveNow[0]:
        return bool(MANAGER.saveNow())
    MANAGER.markTracksDirty()
    return True


def command(params, origin):
    action = params[0] if params else None
    first = params[1] if len(params) > 1 else None
    second = params[2] if len(params) > 2 else None
    if action == ShadowRealm.BANISH:
        return banish(first, second)
    if action == ShadowRealm.RESTORE:
        return restore((origin or {}).get("entityId"), first)
    if action == ShadowRealm.KILL:
        return kill(first)
    return Commands.text("shadow.bad_action", action), True


def _missing(keyText, store):
    if not store:
        return Commands.text("shadow.empty")
    saved = "、".join("%s（%s）" % (key, Commands.plain(store[key].get("name") or "")) for key in sorted(store))
    if not keyText:
        return Commands.text("shadow.list", saved)
    return Commands.text("shadow.missing", keyText, saved)


def _trainOf(trainText):
    trainId = ShadowRealm.trainKey(trainText)
    train = MANAGER.trains.get(trainId) if trainId else None
    if train is not None:
        return train, None
    named = trainsNamed(trainText) if trainText else []
    if len(named) == 1:
        return named[0], None
    if named:
        return None, Commands.text("shadow.same_name", trainText, len(named))
    return None, Commands.text("shadow.no_train", trainText or "")


def banish(trainText, keyText):
    train, problem = _trainOf(trainText)
    if train is None:
        return problem, True
    key = ShadowRealm.shadowKey(keyText)
    if key is None:
        return Commands.text("shadow.bad_key", keyText or ""), True
    store = _store()
    if key in store:
        return Commands.text("shadow.duplicate", key), True
    name = Commands.plain(train.name)
    train.navigation.cancelNavigation()
    train.speed = 0.0
    store[key] = ShadowRealm.entryOf(train, name)
    if not _save(store):
        return Commands.text("shadow.not_saved", name), True
    MANAGER.removeTrain(train.id)
    _saveRailway()
    return Commands.text("shadow.banished", name), False


def restore(playerId, keyText):
    if not playerId:
        return Commands.text("player_only"), True
    key = ShadowRealm.shadowKey(keyText)
    store = _store()
    entry = store.get(key) if key else None
    if entry is None:
        return _missing(keyText, store), True
    _pending[playerId] = key
    _armed.discard(playerId)
    name = Commands.plain(entry.get("name") or "")
    _tip(playerId, ShadowRealm.RELOCATE_HINT % name)
    return Commands.text("shadow.restore_hint", name), False


def kill(keyText):
    key = ShadowRealm.shadowKey(keyText)
    store = _store()
    entry = store.pop(key, None) if key else None
    if entry is None:
        return _missing(keyText, store), True
    name = Commands.plain(entry.get("name") or "")
    if not _save(store):
        return Commands.text("shadow.not_changed", name), True
    for playerId in [player for player, pending in _pending.items() if pending == key]:
        _drop(playerId)
    return Commands.text("shadow.killed", name), False


def _drop(playerId):
    _pending.pop(playerId, None)
    _armed.discard(playerId)


def restoreAt(playerId, dimensionId, pos):
    key = _pending.get(playerId)
    store = _store()
    entry = store.get(key) if key else None
    if entry is None:
        _drop(playerId)
        return None, _missing(key, store)
    if int(entry.get("dimension", dimensionId)) != int(dimensionId):
        return None, ShadowRealm.OTHER_DIMENSION
    data = entry.get("data") or {}
    if data.get("id") in MANAGER.trains:
        return None, ShadowRealm.RELOCATE_INVALID
    train = Train.fromDict(data, MANAGER.graphs)
    target = {"pos": tuple(int(v) for v in pos)}
    result = _probeAt(train, playerId, dimensionId, target)
    if result is not None and result.get("ok"):
        train.graph = result["graph"]
        result = _probeAt(train, playerId, dimensionId, target)
    if result is None or not result.get("ok") or not relocate(train, result["graph"], result):
        return None, ShadowRealm.RELOCATE_INVALID
    store.pop(key, None)
    if not _save(store):
        return None, Commands.text("shadow.not_changed", Commands.plain(entry.get("name") or ""))
    MANAGER.addTrain(train)
    if not hasTag(train, Handcars.TAG):
        tryToParkNearby(train, PARK_DISTANCE)
    if not _saveRailway():
        MANAGER.removeTrain(train.id)
        store[key] = entry
        _save(store)
        return None, Commands.text("shadow.not_changed", Commands.plain(entry.get("name") or ""))
    _drop(playerId)
    train.status.displayInformation(ShadowRealm.STATUS_RESTORED, True)
    return train, ShadowRealm.RELOCATE_SUCCESS


def _onItemUseOn(args):
    playerId = args.get("entityId")
    if not playerId or playerId not in _pending or args.get("ret"):
        return
    if (args.get("itemDict") or {}).get("newItemName") != ShadowRealm.WRENCH:
        return
    if isShifting(playerId):
        args["ret"] = True
        _drop(playerId)
        _tip(playerId, ShadowRealm.RELOCATE_ABORT)
        return
    dimensionId = int(args.get("dimensionId", 0) or 0)
    pos = (int(args.get("x", 0)), int(args.get("y", 0)), int(args.get("z", 0)))
    if getShapeAt(dimensionId, pos) is None:
        return
    args["ret"] = True
    train, message = restoreAt(playerId, dimensionId, pos)
    _tip(playerId, message)
    if train is not None:
        swing(playerId)


def _onPlayerLeft(args):
    _drop(args.get("id"))


def watchHands():
    carried = serverApi.GetMinecraftEnum().ItemPosType.CARRIED
    for playerId in list(_pending):
        item = compFactory.CreateItem(playerId).GetPlayerItem(carried, 0) or {}
        if item.get("newItemName") == ShadowRealm.WRENCH:
            _armed.add(playerId)
        elif playerId in _armed:
            _drop(playerId)
            _tip(playerId, ShadowRealm.RELOCATE_ABORT)


class RailwaysShadowRealmSystem(System):
    requiredComponents = []

    def __init__(self, world):
        super(RailwaysShadowRealmSystem, self).__init__(world)
        self._tick = 0

    def update(self, dt=0):
        self._tick += 1
        if _pending and self._tick % WATCH_TICKS == 0:
            watchHands()
