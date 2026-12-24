# -*- coding: utf-8 -*-

import math

from . import DeployerPlayer, Palettes

STATE_STYLE = "railways:style"
STATE_AXIS = "railways:axis"
STATE_RAISED = "railways:raised"
STYLES = ("gullet", "smokebox", "flat")
DEFAULT_STYLE = "flat"
AXES = ("x", "z")
KINDS = ("locometal_boiler", "brass_wrapped_locometal_boiler", "copper_wrapped_locometal_boiler",
         "iron_wrapped_locometal_boiler")
BLOCKS = frozenset(Palettes.blockOf(kind, color) for kind in KINDS for color in Palettes.COLORS)
WRENCH = "create:wrench"
FACE_AXIS = {0: "y", 1: "y", 2: "z", 3: "z", 4: "x", 5: "x"}
AXIS_STEPS = {"x": ((-1, 0, 0), (1, 0, 0)), "z": ((0, 0, -1), (0, 0, 1))}
FACING_AXIS = {"north": "z", "south": "z", "west": "x", "east": "x"}
_OTHER_AXIS = {"x": "z", "z": "x"}
SECTION = (-0.4375, 1.4375)
RAISED_SECTION = (0.0, 1.875)


def isBoiler(blockName):
    return blockName in BLOCKS


def horizontalAxis(yaw):
    quadrant = int(math.floor(float(yaw) / 90.0 + 0.5)) & 3
    return "z" if quadrant in (0, 2) else "x"


def placedStates(face, yaw, raised):
    axis = FACE_AXIS.get(face)
    if axis is None:
        return None
    if axis == "y":
        axis = horizontalAxis(yaw)
    return {STATE_STYLE: DEFAULT_STYLE, STATE_AXIS: axis, STATE_RAISED: bool(raised)}


def deployedStates(face):
    return {STATE_STYLE: DEFAULT_STYLE, STATE_AXIS: FACING_AXIS[DeployerPlayer.facingOf(int(face))], STATE_RAISED: False}


def transformed(states, axis, turns):
    out = dict(states)
    if axis == "y" and int(turns) % 2:
        out[STATE_AXIS] = _OTHER_AXIS.get(states.get(STATE_AXIS), states.get(STATE_AXIS))
    return out


def wrenched(states, face):
    axis = states.get(STATE_AXIS)
    faceAxis = FACE_AXIS.get(face)
    out = dict(states)
    if faceAxis == axis:
        style = states.get(STATE_STYLE)
        index = STYLES.index(style if style in STYLES else DEFAULT_STYLE)
        out[STATE_STYLE] = STYLES[(index + 1) % len(STYLES)]
        return out
    if faceAxis == "y" and axis in AXES:
        out[STATE_AXIS] = _OTHER_AXIS[axis]
        return out
    return None


def helperTarget(pos, axis, clickPos, limit, alongAt, replaceableAt):
    if axis not in AXIS_STEPS:
        return None
    hit = [float(clickPos[i]) - 0.5 for i in range(3)]

    def distance(step):
        return sum((step[i] - hit[i]) ** 2 for i in range(3))

    for step in sorted(AXIS_STEPS[axis], key=distance):
        count = 0
        at = tuple(pos[i] + step[i] for i in range(3))
        while count < limit and alongAt(at):
            count += 1
            at = tuple(at[i] + step[i] for i in range(3))
        if count >= limit:
            continue
        if replaceableAt(at):
            return at
    return None


def helperStates(states):
    return {STATE_STYLE: DEFAULT_STYLE, STATE_AXIS: states.get(STATE_AXIS, AXES[0]),
            STATE_RAISED: bool(states.get(STATE_RAISED, False))}


def outlineBox(pos, states):
    vertical = RAISED_SECTION if states.get(STATE_RAISED) else SECTION
    spans = [(0.0, 1.0), vertical, SECTION] if states.get(STATE_AXIS) == "x" else [SECTION, vertical, (0.0, 1.0)]
    return tuple(pos[i] + spans[i][0] for i in range(3)), tuple(pos[i] + spans[i][1] for i in range(3))
