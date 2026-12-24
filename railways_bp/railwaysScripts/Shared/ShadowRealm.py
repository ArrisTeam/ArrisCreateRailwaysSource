# -*- coding: utf-8 -*-

import json
import re

STORE_KEY = "railways:shadow_trains"
BANISH, RESTORE, KILL = "banish", "restore", "kill"
ACTIONS = (BANISH, RESTORE, KILL)
WRENCH = "create:wrench"

STATUS_BANISHED = "被驱逐到暗影领域"
STATUS_RESTORED = "从暗影领域中复原"
RELOCATE_HINT = "点击一个轨道来重新安置 %s，潜行并点击以取消"
RELOCATE_ABORT = "重新安置被取消"
RELOCATE_INVALID = "无法重新安置列车到此处"
RELOCATE_SUCCESS = "重新安置成功"
OTHER_DIMENSION = "要回到这列车原来的维度才能放回"

_NAMESPACE = re.compile(r"^[a-z0-9_.\-]+$")
_PATH = re.compile(r"^[a-z0-9_.\-/]+$")
_HEX = re.compile(r"^[0-9a-f]+$")


def shadowKey(text):
    if not isinstance(text, str) or not text:
        return None
    namespace, _sep, path = text.rpartition(":") if ":" in text else ("minecraft", ":", text)
    if not namespace or not path or not _NAMESPACE.match(namespace) or not _PATH.match(path):
        return None
    return namespace + ":" + path


def trainKey(text):
    if not isinstance(text, str):
        return None
    key = text.replace("-", "").strip().lower()
    return key if key and _HEX.match(key) else None


def entryOf(train, name):
    carriages = getattr(train, "carriages", None) or ()
    dimension = int(carriages[0].dimension) if carriages else 0
    data = train.toDict()
    data["carriages"] = [dict((key, value) for key, value in carriage.items() if key not in ("passengers", "portalPlayers"))
                         for carriage in data.get("carriages") or ()]
    return {"id": str(train.id), "name": name, "dimension": dimension, "data": data}


def writeStore(store):
    return _plain(store)


def readStore(stored):
    if not stored:
        return {}
    return _plain(json.loads(stored["json"])) if "json" in stored else dict(stored)


def _plain(value):
    if isinstance(value, dict):
        return dict((_plain(key), _plain(item)) for key, item in value.items())
    if isinstance(value, list):
        return [_plain(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_plain(item) for item in value)
    if type(value) is not str and isinstance(value, type(u"")):
        return value.encode("utf-8")
    return value
