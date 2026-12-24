# -*- coding: utf-8 -*-

from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Configs

compFactory = serverApi.GetEngineCompFactory()
_state = {"values": None}


def _values():
    if _state["values"] is None:
        stored = compFactory.CreateExtraData(levelId).GetExtraData(Configs.CONFIG_KEY)
        _state["values"] = Configs.sanitized(stored)
    return _state["values"]


def option(key):
    return _values().get(key, Configs.default(key))


def setOption(key, value):
    values = dict(_values())
    if value is None:
        values.pop(key, None)
    else:
        values[key] = value
    if not compFactory.CreateExtraData(levelId).SetExtraData(Configs.CONFIG_KEY, dict(values), True):
        return False
    _state["values"] = values
    return True


def forget():
    _state["values"] = None
