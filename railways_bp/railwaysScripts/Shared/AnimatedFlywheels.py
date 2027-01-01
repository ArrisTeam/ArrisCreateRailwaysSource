# -*- coding: utf-8 -*-

import math

from . import Flywheels, Palettes

MOUNTED_ENTITY = "railways:mounted_flywheel"
WHEEL_RADIUS = 1.4375
AXIS_STATE = "create:axis"
TEX_VAR = "query.mod.flywheel_tex"
ANGLE_VAR = "query.mod.flywheel_angle"
SHAFT_VAR = "query.mod.flywheel_shaft"
PARITY = "parity"
CARRIAGE_KIND = "carriage"
BLOCKS = (Flywheels.MAIN_FLYWHEEL,) + tuple(Palettes.blockOf(Flywheels.KIND, color) for color in Palettes.COLORS)
_CORE = {"x": (0.0, 0.0, -90.0), "y": (0.0, 0.0, 0.0), "z": (-90.0, 0.0, 0.0)}


def parityData(pos):
    return {PARITY: [int(v) % 2 for v in pos]}


def textureIndex(blockName):
    return BLOCKS.index(blockName) if blockName in BLOCKS else 0


def axisOf(states):
    axis = (states or {}).get(AXIS_STATE, "y")
    return axis if axis in _CORE else "y"


def coreEuler(states):
    return _CORE[axisOf(states)]


def blockEuler(states):
    x, y, z = coreEuler(states)
    return 0.0 - x, y, 0.0 - z


def directionOf(forward):
    if not forward or len(forward) < 3:
        return None
    ax, az = -float(forward[0]), -float(forward[2])
    if abs(ax) < 1e-6 and abs(az) < 1e-6:
        return None
    if abs(az) >= abs(ax):
        return "south" if az > 0 else "north"
    return "east" if ax > 0 else "west"


def animated(states, direction):
    axis = axisOf(states)
    if axis == "y" or direction is None:
        return False
    if direction in ("north", "south"):
        return axis != "z"
    return axis != "x"


def angleStep(distance, direction):
    step = 360.0 * float(distance) / (2.0 * math.pi * WHEEL_RADIUS)
    return -step if direction in ("south", "west") else step


def rotate(quat, vector):
    qx, qy, qz, qw = quat
    vx, vy, vz = vector
    tx = 2.0 * (qy * vz - qz * vy)
    ty = 2.0 * (qz * vx - qx * vz)
    tz = 2.0 * (qx * vy - qy * vx)
    return (vx + qw * tx + (qy * tz - qz * ty), vy + qw * ty + (qz * tx - qx * tz), vz + qw * tz + (qx * ty - qy * tx))


def travelled(before, after, quat, forward):
    worldForward = rotate(quat, forward)
    return sum((after[i] - before[i]) * worldForward[i] for i in range(3))
