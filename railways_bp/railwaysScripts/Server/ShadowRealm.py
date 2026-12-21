# -*- coding: utf-8 -*-

from ..CreateSDK.ShadowRealm import MANAGER, Train, _probeAt, _tip, getShapeAt, isShifting
from ..CreateSDK.ShadowRealm import apply as relocate
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Commands, ShadowRealm
from .Commands import addHandler
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()
_pending = {}


def registerShadowRealm(ctx):
    addHandler(Commands.SHADOW_REALM, command)
    listenServerEvent("ServerItemUseOnEvent", _onItemUseOn)


def _store():
    return ShadowRealm.readStore(compFactory.CreateExtraData(levelId).GetExtraData(ShadowRealm.STORE_KEY))


def _save(store):
    return bool(compFactory.CreateExtraData(levelId).SetExtraData(ShadowRealm.STORE_KEY, ShadowRealm.writeStore(store), True))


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


def banish(trainText, keyText):
    trainId = ShadowRealm.trainKey(trainText)
    train = MANAGER.trains.get(trainId) if trainId else None
    if train is None:
        return Commands.text("shadow.no_train", str(trainText or "")[:5]), True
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
    return Commands.text("shadow.banished", name), False


def restore(playerId, keyText):
    if not playerId:
        return Commands.text("shadow.player_only"), True
    key = ShadowRealm.shadowKey(keyText)
    entry = _store().get(key) if key else None
    if entry is None:
        return Commands.text("shadow.missing", keyText or ""), True
    _pending[playerId] = key
    name = Commands.plain(entry.get("name") or "")
    _tip(playerId, ShadowRealm.RELOCATE_HINT % name)
    return Commands.text("shadow.restore_hint", name), False


def kill(keyText):
    key = ShadowRealm.shadowKey(keyText)
    store = _store()
    entry = store.pop(key, None) if key else None
    if entry is None:
        return Commands.text("shadow.missing", keyText or ""), True
    _save(store)
    for playerId in [player for player, pending in _pending.items() if pending == key]:
        _pending.pop(playerId, None)
    return Commands.text("shadow.killed", Commands.plain(entry.get("name") or "")), False


def restoreAt(playerId, dimensionId, pos):
    key = _pending.get(playerId)
    store = _store()
    entry = store.get(key) if key else None
    if entry is None:
        _pending.pop(playerId, None)
        return None, Commands.text("shadow.missing", key or "")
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
    MANAGER.addTrain(train)
    store.pop(key, None)
    _save(store)
    _pending.pop(playerId, None)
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
        _pending.pop(playerId, None)
        _tip(playerId, ShadowRealm.RELOCATE_ABORT)
        return
    dimensionId = int(args.get("dimensionId", 0) or 0)
    pos = (int(args.get("x", 0)), int(args.get("y", 0)), int(args.get("z", 0)))
    if getShapeAt(dimensionId, pos) is None:
        return
    args["ret"] = True
    _train, message = restoreAt(playerId, dimensionId, pos)
    _tip(playerId, message)
