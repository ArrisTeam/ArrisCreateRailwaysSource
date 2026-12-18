# -*- coding: utf-8 -*-

from ..QuModLibs.Server import _loaderSystem, regModLoadFinishHandler, serverApi
from ..Shared import Advancements

_state = {"api": None, "listening": False}


class _ReadyListener(object):
    def onReady(self, args):
        api = (args or {}).get("api")
        if api is not None:
            _attach(api)


_listener = _ReadyListener()


def registerAdvancements(ctx):
    if connect():
        return
    regModLoadFinishHandler(connect)
    if not _state["listening"]:
        _state["listening"] = True
        namespace, systemName, eventName = Advancements.READY_EVENT
        _loaderSystem.ListenForEvent(namespace, systemName, eventName, _listener, _listener.onReady)


def connect():
    if _state["api"] is not None:
        return True
    api = serverApi.ImportModule(Advancements.API_MODULE)
    if api is None:
        return False
    return _attach(api)


def _attach(api):
    if _state["api"] is not None:
        return True
    _state["api"] = api
    api.registerAdvancements(Advancements.nodes())
    api.listenOnPlayerReady(_onPlayerReady)
    return True


def _onPlayerReady(event):
    award((event or {}).get("playerId"), Advancements.ROOT)


def award(playerId, nodeId):
    if not playerId or not connect():
        return False
    return bool(_state["api"].setFinish(playerId, nodeId))
