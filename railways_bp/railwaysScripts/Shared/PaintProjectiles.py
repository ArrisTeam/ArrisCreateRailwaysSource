# -*- coding: utf-8 -*-

import copy
import math

from . import PaintPitchers, Palettes
from .Paint import COLORS, PAINT, colorName

AMMO_TYPE = "railways:paint_pitcher"
BLOB_ENTITY = "railways:paint_blob"
BLOB_VARIABLE = "query.mod.railways_paint_blob"
SAND_BLOB = "sand"
BLOBS = tuple(name for name, _, _ in COLORS) + (SAND_BLOB,)
LEVELS_PER_SHOT = 8
SPLASH_CUBE = 8
SPLASH_RADIUS = 5
FACE_OFFSETS = {0: (0, -1, 0), 1: (0, 1, 0), 2: (0, 0, -1), 3: (0, 0, 1), 4: (-1, 0, 0), 5: (1, 0, 0)}
_FAR = 1.7976931348623157e308
_rays = []


def ammoSpec():
    return {
        "items": list(PaintPitchers.FILLED),
        "damage": 3,
        "reload_ticks": 15,
        "velocity_multiplier": 1.25,
        "knockback": 1.5,
        "render_mode": {"type": "create:tumble"},
        "on_entity_hit": {"type": "create:potion_effect", "effect": "minecraft:poison", "level": 1, "ticks": 100,
                          "recoverable": False},
    }


def blobOf(itemName):
    fluid = PaintPitchers.fluidOf(itemName)
    if fluid is None:
        return None
    return colorName(fluid[1]) if fluid[0] == PAINT else SAND_BLOB


def blobIndex(itemName):
    blob = blobOf(itemName)
    return BLOBS.index(blob) if blob in BLOBS else 0


def paintColor(itemName):
    fluid = PaintPitchers.fluidOf(itemName)
    if fluid is None:
        return None
    if fluid[0] == PAINT:
        return colorName(fluid[1])
    return Palettes.NETHERITE


def splitShot(ammo):
    fluid = PaintPitchers.fluidOf((ammo or {}).get("newItemName"))
    if fluid is None:
        return 0, None
    levels = PaintPitchers.levelsOf(ammo)
    used = min(levels, LEVELS_PER_SHOT)
    rest = (levels - used) * PaintPitchers.FLUID_PER_LEVEL
    return used, PaintPitchers.write(copy.deepcopy(ammo), fluid[0], rest, fluid[1])


def payloadLevels(payload):
    levels = (payload or {}).get("levels")
    if isinstance(levels, bool) or not isinstance(levels, (int, float)):
        return LEVELS_PER_SHOT
    return max(0, min(LEVELS_PER_SHOT, int(levels)))


def hitRepaint(blockName, color):
    found = Palettes.styleOf(blockName)
    if found is None or found[1] == color:
        return None, None
    return Palettes.blockOf(found[0], color), found[1]


def splashSource(hitPos, face):
    offset = FACE_OFFSETS.get(face, (0, 0, 0))
    return hitPos[0] + offset[0], hitPos[1] + offset[1], hitPos[2] + offset[2]


def splashTargets(source, hitPos, color, hitColor, nameAt, replaceable):
    checked = set()
    targets = []
    for ray in _splashRays():
        pos = None
        for dx, dy, dz in ray:
            cell = (source[0] + dx, source[1] + dy, source[2] + dz)
            if not replaceable(nameAt(cell)):
                pos = cell
                break
        if pos is None or pos in checked:
            continue
        checked.add(pos)
        found = Palettes.styleOf(nameAt(pos))
        if found is None or found[1] == color or (hitColor is not None and found[1] != hitColor):
            continue
        targets.append((pos, Palettes.blockOf(found[0], color)))
    targets.sort(key=lambda target: (_distSqr(target[0], hitPos), target[0]))
    return targets


def _distSqr(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def _splashRays():
    if not _rays:
        cube, radius = SPLASH_CUBE, SPLASH_RADIUS
        span = range(-cube, cube + 1)
        for x0 in span:
            for y0 in span:
                for z0 in span:
                    if cube not in (abs(x0), abs(y0), abs(z0)):
                        continue
                    dist = math.sqrt(x0 * x0 + y0 * y0 + z0 * z0)
                    end = (0.5 + radius * x0 / dist, 0.5 + radius * y0 / dist, 0.5 + radius * z0 / dist)
                    _rays.append(tuple(rayCells((0.5, 0.5, 0.5), end)))
    return _rays


def _sign(value):
    return (value > 0) - (value < 0)


def _frac(value):
    return value - math.floor(value)


def rayCells(start, end):
    if tuple(start) == tuple(end):
        return []
    far = [end[n] + -1.0e-7 * (start[n] - end[n]) for n in range(3)]
    near = [start[n] + -1.0e-7 * (end[n] - start[n]) for n in range(3)]
    cell = [int(math.floor(value)) for value in near]
    cells = [tuple(cell)]
    steps = [_sign(far[n] - near[n]) for n in range(3)]
    deltas = [(steps[n] / (far[n] - near[n])) if steps[n] else _FAR for n in range(3)]
    reach = [deltas[n] * ((1.0 - _frac(near[n])) if steps[n] > 0 else _frac(near[n])) for n in range(3)]
    while reach[0] <= 1.0 or reach[1] <= 1.0 or reach[2] <= 1.0:
        if reach[0] < reach[1]:
            axis = 0 if reach[0] < reach[2] else 2
        else:
            axis = 1 if reach[1] < reach[2] else 2
        cell[axis] += steps[axis]
        reach[axis] += deltas[axis]
        cells.append(tuple(cell))
    return cells
