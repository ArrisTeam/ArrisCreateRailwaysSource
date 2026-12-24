# -*- coding: utf-8 -*-

import math

ANDESITE_SWITCH = "railways:track_switch_andesite"
BRASS_SWITCH = "railways:track_switch_brass"
BLOCKS = {ANDESITE_SWITCH: False, BRASS_SWITCH: True}
POINT_TYPE = "railways:switch"

NORMAL = "normal"
REVERSE_LEFT = "reverse_left"
REVERSE_RIGHT = "reverse_right"
STATES = (NORMAL, REVERSE_LEFT, REVERSE_RIGHT)
_DIRECTION = {NORMAL: 0, REVERSE_LEFT: -1, REVERSE_RIGHT: 1}

NONE = "none"
TO_RIGHT = "to_right"
TO_LEFT = "to_left"

AUTO = "auto"
MANUAL = "manual"

_STRAIGHT_CUTOFF = 0.2

STATE_FACING = "minecraft:cardinal_direction"
_CLOCKWISE = {"north": "east", "east": "south", "south": "west", "west": "north"}

SOURCE_ID = "railways:track_switch_source"
SOURCE_REFRESH_TICKS = 40
TEXTS = {
    "display_source.track_switch_andesite_source": "转辙器状态",
    "display_source.switch.normal": "直行",
    "display_source.switch.reverse_left": "左转",
    "display_source.switch.reverse_right": "右转",
    "tooltip.switch.header": "转辙器信息：",
    "tooltip.switch.state": "转辙器状态：",
    "switch.state.normal": "-> 直行",
    "switch.state.reverse_left": "-> 左转",
    "switch.state.reverse_right": "-> 右转",
}

OVERLAY_ENTITY = "railways:switch_overlay"
OVERLAYS = ("none", "3way_straight", "3way_left", "3way_right", "left_straight", "left_turn", "right_straight", "right_turn",
            "2way_left", "2way_right")


AUTO_BOX_KEY = "auto_mode"
AUTO_BOX_LOCATION = (12 / 16.0, 4.5 / 16.0, 4 / 16.0)
AUTO_BOX_REACH = 0.25
_HORIZONTAL_ANGLE = {"south": 0.0, "north": 180.0, "west": -90.0, "east": -270.0}
ICON_DIR = "textures/railways/gui/value_box/"
AUTO_ICONS = {AUTO: "railways:switch_auto", MANUAL: "railways:switch_manual"}
AUTO_ICON_TEXTURES = {"railways:switch_auto": ICON_DIR + "switch_auto", "railways:switch_manual": ICON_DIR + "switch_manual"}
AUTO_MODE_TITLE = "转辙器控制模式"
AUTO_MODE_TEXTS = {AUTO: "列车自动拨：开", MANUAL: "列车自动拨：关（只认手拨与红石）"}
CLIPBOARD_KEY = "AutoMode"
AUTO_MODES = (MANUAL, AUTO)


def autoBoxOffset(facing):
    angle = math.radians(_HORIZONTAL_ANGLE.get(facing, 0.0))
    x, y, z = (v - 0.5 for v in AUTO_BOX_LOCATION)
    sin, cos = math.sin(angle), math.cos(angle)
    return (x * cos + z * sin + 0.5, y + 0.5, z * cos - x * sin + 0.5)


def autoBoxRotation(facing):
    return (("y", _HORIZONTAL_ANGLE.get(facing, 0.0) - 90.0), ("x", 90.0))


def hitsAutoBox(facing, hit):
    return sum((float(at) - center) ** 2 for at, center in zip(hit, autoBoxOffset(facing))) < AUTO_BOX_REACH ** 2


def wrenchedFacing(facing, face):
    return _CLOCKWISE.get(facing) if face in (0, 1) else None


def clipboardData(mode):
    return {"Value": AUTO_MODES.index(mode) if mode in AUTO_MODES else 0, "Row": 0}


def clipboardMode(data):
    try:
        index = int(data["Value"]) if "Row" in data else None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return None if index is None else AUTO_MODES[max(0, min(len(AUTO_MODES) - 1, index))]


def fromSteer(steer, forward):
    if not steer:
        return NORMAL
    return REVERSE_LEFT if (steer < 0) == bool(forward) else REVERSE_RIGHT


def sourceText(state):
    return TEXTS["display_source.switch." + (state if state in STATES else NORMAL)]


def goggleRows(state):
    lines = (("tooltip.switch.header", "white"), ("tooltip.switch.state", "yellow"),
             ("switch.state." + (state if state in STATES else NORMAL), "yellow"))
    return [{"label": "", "value": TEXTS[key], "unit": "", "color": color} for key, color in lines]


def overlayIndex(state, exitBits):
    bits = int(exitBits)
    if bits == 7:
        name = {REVERSE_LEFT: "3way_left", REVERSE_RIGHT: "3way_right"}.get(state, "3way_straight")
    elif bits == 3:
        name = "left_straight" if state == NORMAL else "left_turn"
    elif bits == 5:
        name = "right_straight" if state == NORMAL else "right_turn"
    elif bits == 6:
        name = "2way_left" if state == REVERSE_LEFT else "2way_right"
    else:
        name = "none"
    return OVERLAYS.index(name)


def _canGoRight(constraint):
    return constraint != TO_LEFT


def _canGoLeft(constraint):
    return constraint != TO_RIGHT


def canSwitchTo(state, nextState, constraint):
    if constraint == TO_LEFT:
        return _DIRECTION[nextState] <= _DIRECTION[state]
    if constraint == TO_RIGHT:
        return _DIRECTION[nextState] >= _DIRECTION[state]
    return True


def nextStateFor(state, exits, constraint=NONE):
    if state == NORMAL:
        if exits.get(REVERSE_RIGHT) and _canGoRight(constraint):
            return REVERSE_RIGHT
        if exits.get(REVERSE_LEFT) and _canGoLeft(constraint):
            return REVERSE_LEFT
    elif state == REVERSE_RIGHT:
        order = (REVERSE_LEFT, NORMAL) if constraint == NONE else (NORMAL, REVERSE_LEFT)
        for candidate in order:
            if exits.get(candidate) and _canGoLeft(constraint):
                return candidate
    elif state == REVERSE_LEFT:
        if exits.get(NORMAL) and _canGoRight(constraint):
            return NORMAL
        if exits.get(REVERSE_RIGHT) and _canGoRight(constraint):
            return REVERSE_RIGHT
    return state


def validState(state, exits):
    if exits.get(state):
        return state
    for candidate in STATES:
        if exits.get(candidate):
            return candidate
    return NORMAL


def analogOutput(state):
    return {NORMAL: 0, REVERSE_LEFT: 1, REVERSE_RIGHT: 2}.get(state, 0)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _normalize(v):
    length = (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) ** 0.5
    return (v[0] / length, v[1] / length, v[2] / length) if length else (0.0, 0.0, 0.0)


def _side(forward, direction):
    return forward[0] * direction[2] - forward[2] * direction[0]


def classifyExits(edgeFrom, edgeTo, switchPoint, exits):
    forward = _sub(edgeTo, edgeFrom)
    kept = [e for e in exits if sum(f * d for f, d in zip(forward, _sub(e, switchPoint))) > 0]
    unit = _normalize(forward)
    kept.sort(key=lambda e: _side(unit, _sub(e, switchPoint)))
    if len(kept) == 1:
        return {NORMAL: kept[0]}
    if len(kept) == 2:
        first = _side(unit, _normalize(_sub(kept[0], switchPoint)))
        second = _side(unit, _normalize(_sub(kept[1], switchPoint)))
        if first < 0 and second <= _STRAIGHT_CUTOFF:
            return {REVERSE_LEFT: kept[0], NORMAL: kept[1]}
        if first >= -_STRAIGHT_CUTOFF and second > 0:
            return {NORMAL: kept[0], REVERSE_RIGHT: kept[1]}
        return {REVERSE_LEFT: kept[0], REVERSE_RIGHT: kept[1]}
    if len(kept) == 3:
        return {REVERSE_LEFT: kept[0], NORMAL: kept[1], REVERSE_RIGHT: kept[2]}
    return {}


def stateForExit(exitsByState, location):
    for state, exit_ in exitsByState.items():
        if exit_ == location:
            return state
    return None


def facingBoneYaw(facing):
    angle = {"south": 0.0, "west": -90.0, "north": 180.0, "east": 90.0}.get(facing, 0.0)
    turned = (-angle) % 360.0
    return turned - 360.0 if turned > 180.0 else turned


def flagTarget(automatic, state, exitBits):
    if not automatic:
        return {REVERSE_LEFT: 90.0, REVERSE_RIGHT: -90.0}.get(state, 0.0)
    tilt = 0.40 * 180.0 / 3.141592653589793
    twoExits = bin(int(exitBits)).count("1") == 2
    if state == REVERSE_LEFT or (state == NORMAL and twoExits and exitBits & 4):
        return -tilt
    if state == REVERSE_RIGHT or (state == NORMAL and twoExits and exitBits & 2):
        return tilt
    return 0.0
