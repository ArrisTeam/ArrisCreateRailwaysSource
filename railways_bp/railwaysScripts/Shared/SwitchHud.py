# -*- coding: utf-8 -*-

from . import Switches

EVENT = "RailwaysSwitchHud"
SEARCH_COOLDOWN = 5
MIN_SEARCH = 32.0
MAX_SEARCH = 500.0

CLEAR = {"s": None}

CHASE = 0.5
_SETTLE = 1e-5
SHOWN = 0.99

TEXTURE_DIR = "textures/railways/gui/train_hud_switch/"
SIZES = {
    "brass": (42, 16), "andesite": (42, 16),
    "left": (10, 10), "straight": (10, 10), "right": (10, 10),
    "left_wrong": (10, 10), "straight_wrong": (10, 10), "right_wrong": (10, 10),
    "locked": (10, 10),
}
PANEL_X = 131
ICON_Y = -13
LOCK_X = 134
_ICONS = {Switches.NORMAL: ("straight", 152), Switches.REVERSE_LEFT: ("left", 142),
          Switches.REVERSE_RIGHT: ("right", 162)}


def searchDistance(speed, acceleration):
    acceleration = max(float(acceleration), 1e-6)
    return min(MAX_SEARCH, max(MIN_SEARCH, 1.5 * float(speed) * float(speed) / (2 * acceleration)))


def isWrong(state, headOn, steerState, arrivalState):
    if headOn:
        return steerState != state
    return arrivalState is not None and arrivalState != state


def wanted(headOn, steerState, arrivalState):
    return steerState if headOn else arrivalState


def payload(state, automatic, wrong, locked):
    return {"s": str(state), "a": bool(automatic), "w": bool(wrong), "l": bool(locked)}


def parse(data):
    if not isinstance(data, dict):
        return None
    state = data.get("s")
    state = state.decode("utf-8") if isinstance(state, bytes) else state
    if state not in Switches.STATES:
        return None
    return {"s": str(state), "a": bool(data.get("a")), "w": bool(data.get("w")), "l": bool(data.get("l"))}


def chase(progress, showing):
    target = 1.0 if showing else 0.0
    value = float(progress) + (target - float(progress)) * CHASE
    return target if abs(target - value) < _SETTLE else value


def texture(name):
    return TEXTURE_DIR + name


def sprites(data, automatic, progress):
    out = []
    width, full = SIZES["brass"]
    height = int(full * progress + 0.5)
    if progress > 0 and height > 0:
        out.append((texture("brass" if automatic else "andesite"), PANEL_X, int(-full * progress - 0.5),
                    width, height, 0, 0))
    if progress > SHOWN and data is not None and data["s"] in _ICONS:
        name, x = _ICONS[data["s"]]
        name = name + "_wrong" if data["w"] else name
        out.append((texture(name),) + (x, ICON_Y) + SIZES[name] + (0, 0))
        if data["l"]:
            out.append((texture("locked"), LOCK_X, ICON_Y) + SIZES["locked"] + (0, 0))
    return out
