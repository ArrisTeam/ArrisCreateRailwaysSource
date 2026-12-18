# -*- coding: utf-8 -*-

import json

NAMESPACE = "railways"
ITEM = NAMESPACE + ":conductor_whistle"
FLAG = NAMESPACE + ":conductor_whistle_flag"
STATE_COLOR = NAMESPACE + ":color"
MARKER = "<ConductorFlag>"
DATA_KEY = NAMESPACE + ":whistle"
TIPS_KEY = "ItemCustomTips"
CONDUCTORS_KEY = NAMESPACE + ":conductors"
CONDUCTOR_KEY = NAMESPACE + ":key"
SCHEDULES_KEY = NAMESPACE + ":schedules"
FLAG_TICKS = 100
SCAN_TICKS = 20
RUNTIME_COOLDOWN = 10
PLACE_OFFSETS = ((0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 1, 0))
WHISTLE_SOUND = NAMESPACE + ".conductor_whistle"
BELL_SOUND = "block.bell.hit"
_STRING_TAG = 8
TIP_PREFIX = "%name%%category%\n"

TEXTS = {
    "set": "已绑定到指挥哨",
    "clear": "指挥哨已解绑",
    "success": "列车正在驶向目的地",
    "not_owner": "只有你是列车的所有者时，才能将它绑定至指挥哨",
    "failure.conductor_missing": "未找到指挥机器人，或者它未在驾驶绑定的列车",
    "failure.no_space": "没有放置旗帜的空间",
    "failure.not_bound": "你必须先绑定指挥哨",
    "failure.not_owner": "只有你是列车的所有者时，才能移除它的时刻表",
    "failure.train_missing": "未找到绑定的列车",
    "tool.bound2": "§2已绑定至§r §6指挥机器人§r §e[%s]§r §6和§r §e%s§r §9[%s]§r",
    "tool.not_bound2": "§4未绑定§r",
}


def text(key):
    return TEXTS[key]


def failure(reason):
    return "§c" + TEXTS["failure." + reason]


def flagName(pos):
    return "%s%d, %d, %d" % (MARKER, int(pos[0]), int(pos[1]), int(pos[2]))


def placeCandidates(trackPos):
    return [(trackPos[0] + dx, trackPos[1] + dy, trackPos[2] + dz) for dx, dy, dz in PLACE_OFFSETS]


def _text(value):
    try:
        if isinstance(value, unicode):
            return value.encode("utf-8")
    except NameError:
        pass
    return value


def bindingOf(itemDict):
    entry = ((itemDict or {}).get("userData") or {}).get(DATA_KEY)
    raw = entry.get("__value__") if isinstance(entry, dict) else entry
    try:
        data = json.loads(raw) if raw else None
    except (TypeError, ValueError):
        return None
    if not isinstance(data, dict) or not data.get("train") or not data.get("conductor"):
        return None
    return {"train": str(_text(data["train"])), "conductor": str(_text(data["conductor"])),
            "color": int(data.get("color", 0) or 0)}


def tipOf(binding, trainName):
    return TIP_PREFIX + TEXTS["tool.bound2"] % (binding["conductor"][:5], _text(trainName), binding["train"][:5])


def withBinding(itemDict, binding, trainName):
    item = dict(itemDict)
    userData = dict(item.get("userData") or {})
    tip = tipOf(binding, trainName)
    payload = json.dumps({"train": binding["train"], "conductor": binding["conductor"], "color": int(binding["color"])},
                         sort_keys=True)
    userData[DATA_KEY] = {"__type__": _STRING_TAG, "__value__": str(payload)}
    userData[TIPS_KEY] = {"__type__": _STRING_TAG, "__value__": tip}
    item["userData"] = userData
    item["customTips"] = tip
    return item


def cleared(itemDict):
    item = dict(itemDict)
    userData = dict(item.get("userData") or {})
    userData.pop(DATA_KEY, None)
    userData.pop(TIPS_KEY, None)
    item.pop("customTips", None)
    if userData:
        item["userData"] = userData
    else:
        item.pop("userData", None)
    return item


def controllingKeys(conductorSeats, riders, keyOf):
    keys = set()
    for entry in conductorSeats or ():
        index, sides = int(entry[0]), entry[1]
        if not (sides[0] or sides[1]) or index not in riders:
            continue
        key = keyOf(riders[index])
        if key:
            keys.add(str(key))
    return sorted(keys)


def isWhistleSchedule(schedule, name):
    entries = (schedule or {}).get("entries") or []
    if len(entries) != 1:
        return False
    instruction = entries[0].get("instruction") or {}
    return instruction.get("id") == "destination" and _text((instruction.get("data") or {}).get("Text")) == name


def flagVerdict(trains, name):
    keep = False
    finished = []
    for train in trains:
        runtime = getattr(train, "runtime", None)
        schedule = runtime.getSchedule() if runtime is not None else None
        if schedule is None or not isWhistleSchedule(schedule, name):
            continue
        if not runtime.completed:
            keep = True
            break
        finished.append(train)
    return keep, finished


def _plain(value):
    if isinstance(value, dict):
        return {_plain(key): _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return _text(value)


def readSchedules(raw):
    try:
        data = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        return []
    return [_plain(entry) for entry in data if isinstance(entry, dict)] if isinstance(data, list) else []


def writeSchedules(schedules):
    return str(json.dumps(list(schedules), sort_keys=True))
