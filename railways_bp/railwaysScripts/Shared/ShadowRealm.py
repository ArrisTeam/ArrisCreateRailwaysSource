# -*- coding: utf-8 -*-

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
    return {"id": str(train.id), "name": name, "dimension": dimension, "data": train.toDict()}
