# -*- coding: utf-8 -*-

import copy
import math
import struct

from . import Doors, PaintPitchers, Palettes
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
    ordered = {}
    for cell, name in _reached(source, nameAt, replaceable):
        pos, name = Doors.paintTarget(cell, name)
        if pos != cell and nameAt(pos) != name:
            continue
        found = Palettes.styleOf(name)
        if found is None or found[1] == color or (hitColor is not None and found[1] != hitColor):
            continue
        order = (_distSqr(cell, hitPos), cell, Palettes.blockOf(found[0], color))
        ordered[pos] = min(ordered.get(pos, order), order)
    return [(pos, order[2]) for pos, order in sorted(ordered.items(), key=lambda item: item[1])]


def _reached(source, nameAt, replaceable):
    passes, reached = {}, {}
    for ray in _splashRays():
        for offset in ray:
            free = passes.get(offset)
            if free is None:
                cell = (source[0] + offset[0], source[1] + offset[1], source[2] + offset[2])
                name = nameAt(cell)
                free = passes[offset] = bool(replaceable(name))
                if not free:
                    reached[cell] = name
            if not free:
                break
    return reached.items()


def _distSqr(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def _float(value):
    return struct.unpack("f", struct.pack("f", value))[0]


def _splashRays():
    if not _rays:
        cube, radius = SPLASH_CUBE, SPLASH_RADIUS
        span = range(-cube, cube + 1)
        for x0 in span:
            for y0 in span:
                for z0 in span:
                    if cube not in (abs(x0), abs(y0), abs(z0)):
                        continue
                    dist = _float(math.sqrt(x0 * x0 + y0 * y0 + z0 * z0))
                    end = tuple(0.5 + _float(radius * value / dist) for value in (x0, y0, z0))
                    _rays.append(tuple(rayCells((0.5, 0.5, 0.5), end)))
    return _rays


def _axisWalk(start, end):
    near = start + -1.0e-7 * (end - start)
    far = end + -1.0e-7 * (start - end)
    cell = math.floor(near)
    step = (far > near) - (far < near)
    if not step:
        return int(cell), 0, _FAR, _FAR * (near - cell)
    per = step / (far - near)
    return int(cell), step, per, per * (1.0 - (near - cell) if step > 0 else near - cell)


def rayCells(start, end):
    if tuple(start) == tuple(end):
        return []
    x, stepX, perX, atX = _axisWalk(start[0], end[0])
    y, stepY, perY, atY = _axisWalk(start[1], end[1])
    z, stepZ, perZ, atZ = _axisWalk(start[2], end[2])
    cells = [(x, y, z)]
    while atX <= 1.0 or atY <= 1.0 or atZ <= 1.0:
        if atX < atY and atX < atZ:
            x += stepX
            atX += perX
        elif atX >= atY and atY < atZ:
            y += stepY
            atY += perY
        else:
            z += stepZ
            atZ += perZ
        cells.append((x, y, z))
    return cells
