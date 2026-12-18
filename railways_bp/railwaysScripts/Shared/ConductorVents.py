# -*- coding: utf-8 -*-

from .Conductors import CAPS

NAMESPACE = "railways"
VENT = NAMESPACE + ":conductor_vent"
SLOT_COUNT = 64
MAX_LENGTH = 64
COOLDOWN = 20
AIR = "minecraft:air"
DISGUISE_NAME = "sus"
DISGUISE_PREFIX = "[sus]"
DIRECTIONS = ((0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))
NORTH = (0, 0, -1)
FACE_NORMALS = dict(enumerate(DIRECTIONS))


def slotName(slot):
    return "%s_s%d" % (VENT, slot)


VENTS = frozenset([VENT] + [slotName(slot) for slot in range(SLOT_COUNT)])


def isVent(blockName):
    return blockName in VENTS


def _add(pos, direction):
    return pos[0] + direction[0], pos[1] + direction[1], pos[2] + direction[2]


def _opposite(direction):
    return -direction[0], -direction[1], -direction[2]


def teleportTarget(ventAt, airAt, start, direction, maxLength=MAX_LENGTH):
    visited = set()
    end = tuple(start)
    panic = maxLength
    while True:
        if panic < 0:
            return None
        panic -= 1
        ahead = _add(end, direction)
        if ahead in visited:
            return None
        if ventAt(ahead):
            visited.add(ahead)
            end = ahead
            continue
        turned = False
        for side in DIRECTIONS:
            if side == direction or side == _opposite(direction):
                continue
            beside = _add(end, side)
            if beside in visited:
                return None
            if ventAt(beside):
                visited.add(beside)
                end, direction, turned = beside, side, True
                break
        if not turned:
            break
    ahead = _add(end, direction)
    if airAt(ahead):
        return ahead
    for side in DIRECTIONS:
        if side == direction or side == _opposite(direction):
            continue
        beside = _add(end, side)
        if beside in visited:
            return None
        if airAt(beside):
            return beside
    return None


def landing(exit, airAt):
    if airAt(_add(exit, (0, 1, 0))):
        return tuple(exit)
    return _add(exit, (0, -1, 0))


def entryDirection(standingBlock, ventPos):
    delta = tuple(int(standingBlock[i]) - int(ventPos[i]) for i in range(3))
    return _opposite(delta) if delta in DIRECTIONS else NORTH


def faceDirection(face):
    normal = FACE_NORMALS.get(int(face))
    return None if normal is None else _opposite(normal)


def customNameOf(itemDict):
    display = ((itemDict or {}).get("userData") or {}).get("display")
    if not isinstance(display, dict):
        return None
    name = display.get("Name")
    if isinstance(name, dict):
        name = name.get("__value__")
    return name if name else None


def isDisguised(helmet):
    if not helmet or helmet.get("newItemName") not in CAPS:
        return False
    name = customNameOf(helmet)
    return bool(name) and (name == DISGUISE_NAME or name.startswith(DISGUISE_PREFIX))


def touchedVents(foot, ventAt, width, height, epsilon=0.03):
    half = width / 2.0
    xs = _axisCells(foot[0] - half, foot[0] + half, epsilon)
    ys = _axisCells(foot[1], foot[1] + height, epsilon)
    zs = _axisCells(foot[2] - half, foot[2] + half, epsilon)
    found = []
    for x, touchX, signX in xs:
        for y, touchY, signY in ys:
            if touchX and touchY:
                continue
            for z, touchZ, signZ in zs:
                if touchZ and (touchX or touchY):
                    continue
                cell = (x, y, z)
                if not ventAt(cell):
                    continue
                if touchX:
                    normal = (signX, 0, 0)
                elif touchY:
                    normal = (0, signY, 0)
                elif touchZ:
                    normal = (0, 0, signZ)
                else:
                    normal = None
                found.append((cell, normal))
    return found


def _axisCells(low, high, epsilon):
    middle = (low + high) / 2.0
    out = []
    for value in range(int((low - epsilon) // 1), int((high + epsilon) // 1) + 1):
        overlap = min(high, value + 1) - max(low, value)
        if overlap >= -epsilon:
            out.append((value, overlap <= epsilon, 1 if value + 0.5 > middle else -1))
    return out


def pushesInto(normal, motion, threshold=1e-3):
    if normal is None or normal == (0, -1, 0):
        return True
    return sum(normal[i] * motion[i] for i in range(3)) > threshold
