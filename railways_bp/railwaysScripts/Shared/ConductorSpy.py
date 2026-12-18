# -*- coding: utf-8 -*-

import json
import math

from .ConductorVents import VENTS
from .Conductors import BUTTONS
from .RemoteControl import GROUND_FRICTION, MOVEMENT_SPEED
from .Trapdoors import BLOCKS as LOCOMETAL_TRAPDOORS

NAMESPACE = "railways"
LENS = NAMESPACE + ":remote_lens"
GOGGLES = "create:goggles"
AIR = "minecraft:air"
DATA_KEY = NAMESPACE + ":remote_lens"
TIPS_KEY = "ItemCustomTips"
TIP_PREFIX = "%name%%category%\n"
_STRING_TAG = 8
BELL_SOUND = "block.bell.hit"
CLICK_VOLUME, CLICK_PITCH = 0.5, 1.1

TEXTS = {
    "set": "传感机械眼已绑定",
    "clear": "传感机械眼已解绑",
    "tool.bound": "绑定到：",
    "tool.conductor_id": "指挥机器人：§6%s§r",
    "tool.bound_usage": "透过绑定的指挥机器人的双眼观察世界",
    "tool.not_bound": "未绑定，对一个头戴工程师护目镜的指挥机器人使用以绑定",
}

EQUIP, UNEQUIP = "equip", "unequip"

FORWARD, BACKWARD, LEFT, RIGHT, JUMP, SPRINT = range(6)
KEY_COUNT = 6
ALL_KEYS = (1 << KEY_COUNT) - 1
KEYCODES = {87: FORWARD, 83: BACKWARD, 65: LEFT, 68: RIGHT, 32: JUMP, 17: SPRINT}

WALK_FACTOR = 0.3
INPUT_DAMPING = 0.98
JUMP_VELOCITY = 0.42
JUMP_DELAY = 10
PICK_RANGE = 5.0

TRAPDOORS = frozenset("minecraft:%s" % name for name in (
    "trapdoor", "spruce_trapdoor", "birch_trapdoor", "jungle_trapdoor", "acacia_trapdoor", "dark_oak_trapdoor",
    "mangrove_trapdoor", "cherry_trapdoor", "bamboo_trapdoor", "crimson_trapdoor", "warped_trapdoor", "pale_oak_trapdoor",
    "iron_trapdoor", "copper_trapdoor", "exposed_copper_trapdoor", "weathered_copper_trapdoor", "oxidized_copper_trapdoor",
    "waxed_copper_trapdoor", "waxed_exposed_copper_trapdoor", "waxed_weathered_copper_trapdoor",
    "waxed_oxidized_copper_trapdoor")) | frozenset(("create:train_trapdoor", "create:framed_glass_trapdoor")) \
    | LOCOMETAL_TRAPDOORS
SPY_USABLE = BUTTONS | TRAPDOORS | VENTS | frozenset(("minecraft:lever",))


def text(key):
    return TEXTS[key]


def isEmpty(itemName):
    return not itemName or itemName == AIR


def interaction(job, itemName, shifting, holdingSchedules, operatorJob, spyJob):
    if isEmpty(itemName) and holdingSchedules:
        return None
    if job == operatorJob and itemName == GOGGLES:
        return EQUIP
    if job == spyJob and shifting and isEmpty(itemName):
        return UNEQUIP
    return None


def canSpyInteract(blockName):
    return blockName in SPY_USABLE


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
    if not isinstance(data, dict) or not data.get("conductor"):
        return None
    return str(_text(data["conductor"]))


def tipOf(key):
    return "%s§2%s§r\n%s\n%s" % (TIP_PREFIX, TEXTS["tool.bound"], TEXTS["tool.conductor_id"] % key[:5],
                                  TEXTS["tool.bound_usage"])


def withBinding(itemDict, key):
    item = dict(itemDict)
    userData = dict(item.get("userData") or {})
    tip = tipOf(key)
    userData[DATA_KEY] = {"__type__": _STRING_TAG, "__value__": str(json.dumps({"conductor": str(key)}))}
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


def keyMask(pressed):
    mask = 0
    for key in pressed:
        if 0 <= key < KEY_COUNT:
            mask |= 1 << key
    return mask


def isDown(mask, key):
    return bool(int(mask) & (1 << key))


def _impulse(positive, negative):
    if positive == negative:
        return 0.0
    return 1.0 if positive else -1.0


DIRECTION_KEYS = (1 << FORWARD) | (1 << BACKWARD) | (1 << LEFT) | (1 << RIGHT)


def _clampUnit(value):
    return max(-1.0, min(1.0, float(value)))


def moveInput(mask, analog=(0.0, 0.0)):
    if int(mask) & DIRECTION_KEYS:
        left = _impulse(isDown(mask, LEFT), isDown(mask, RIGHT))
        forward = _impulse(isDown(mask, FORWARD), isDown(mask, BACKWARD))
    else:
        left, forward = _clampUnit(analog[0]), _clampUnit(analog[1])
    if not isDown(mask, SPRINT):
        left *= WALK_FACTOR
        forward *= WALK_FACTOR
    return left, forward


def walkStep(mask, yaw, analog=(0.0, 0.0)):
    left, forward = moveInput(mask, analog)
    left *= INPUT_DAMPING
    forward *= INPUT_DAMPING
    length = math.sqrt(left * left + forward * forward)
    if length < 1e-7:
        return 0.0, 0.0
    if length > 1.0:
        left, forward = left / length, forward / length
    scale = MOVEMENT_SPEED / (1.0 - GROUND_FRICTION)
    rad = math.radians(float(yaw))
    sin, cos = math.sin(rad), math.cos(rad)
    return (left * cos - forward * sin) * scale, (forward * cos + left * sin) * scale


def clampPitch(pitch):
    return max(-90.0, min(90.0, float(pitch)))


def _finite(value, limit):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and value == value and abs(value) <= limit


def validInput(mask, pitch, yaw, left, forward):
    if not isinstance(mask, int) or isinstance(mask, bool) or not 0 <= mask <= ALL_KEYS:
        return False
    return _finite(pitch, 1e6) and _finite(yaw, 1e6) and _finite(left, 1.0001) and _finite(forward, 1.0001)
