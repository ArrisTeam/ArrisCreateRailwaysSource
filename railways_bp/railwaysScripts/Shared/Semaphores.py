# -*- coding: utf-8 -*-

import math

NAMESPACE = "railways"
SEMAPHORE = NAMESPACE + ":semaphore"
STATE_FACING = "minecraft:cardinal_direction"
STATE_FLIPPED = NAMESPACE + ":flipped"
STATE_UPSIDE_DOWN = NAMESPACE + ":upside_down"
HORIZONTAL = ("north", "south", "west", "east")
OPPOSITE = {"north": "south", "south": "north", "west": "east", "east": "west"}
STEP = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
CLOCKWISE = {"north": "east", "east": "south", "south": "west", "west": "north"}
FACE_NAMES = ("down", "up", "north", "south", "west", "east")

SEARCH_RANGE = 16
LAZY_TICKS = 10

NETHER_BRICK_FENCE = "minecraft:nether_brick_fence"
FENCES = frozenset(["minecraft:%s_fence" % wood for wood in (
    "oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "bamboo", "crimson", "warped",
    "pale_oak")] + [NETHER_BRICK_FENCE])
FENCE_LOW, FENCE_HIGH, FENCE_COLLISION = 0.375, 0.625, 1.5
GIRDERS = frozenset(("create:metal_girder", "create:metal_girder_encased_shaft"))
POLES = FENCES | GIRDERS

POLE_ITEMS = FENCES | frozenset(("create:metal_girder",))

GHOST_STATES = ((STATE_FACING, HORIZONTAL), (STATE_FLIPPED, (False, True)), (STATE_UPSIDE_DOWN, (False, True)))
GHOST_FENCES = tuple(sorted(FENCES))
GHOST_FENCE_ENTITY = NAMESPACE + ":ghost_fence"

SIGNAL, SEMAPHORE_KIND, POLE, OTHER = "signal", "semaphore", "pole", None
RED, YELLOW, GREEN, INVALID = "RED", "YELLOW", "GREEN", "INVALID"
STATES = (RED, YELLOW, GREEN, INVALID)
SIGNAL_BLOCK = "create:track_signal"
NIXIE_BLOCK = "create:nixie_tube"

SIGNAL_SOURCE_ID = NAMESPACE + ":track_signal_source"
SEMAPHORE_TARGET_ID = NAMESPACE + ":semaphore"
SOURCE_REFRESH_TICKS = 40
OVERRIDE_TICKS_FROM_SIGNAL = 43
OVERRIDE_TICKS_OTHER = 103
TARGET_ROWS, TARGET_COLUMNS = 2, 2
TEXTS = {
    "display_source.track_signal_source": "信号状态",
    "display_source.signal.red": "停车",
    "display_source.signal.yellow": "告警",
    "display_source.signal.green": "开放",
    "display_source.signal.invalid": "无效",
    "display_target.semaphore.normal": "普通信号模式",
    "display_target.semaphore.distant": "黄铜信号模式",
}


def kindOf(blockName, isSignal):
    if isSignal:
        return SIGNAL
    if blockName == SEMAPHORE:
        return SEMAPHORE_KIND
    if blockName in POLES:
        return POLE
    return OTHER


def searchSignal(pos, upsideDown, ownUpsideDown, kindAt, searchesUpAt, constantOrder=True):
    x, y, z = pos
    step = 1 if upsideDown else -1
    current = y + step
    semaphoresBelow = 0
    for i in range(SEARCH_RANGE):
        kind = kindAt((x, current, z))
        if kind == SIGNAL:
            return (x, current, z), _isDistant(pos, current, i, upsideDown, ownUpsideDown, semaphoresBelow, kindAt,
                                               searchesUpAt, constantOrder)
        if kind == SEMAPHORE_KIND:
            semaphoresBelow += 1
            if semaphoresBelow > 1:
                return None
        elif kind != POLE:
            return None
        current += step
    return None


def _isDistant(pos, signalY, index, upsideDown, ownUpsideDown, semaphoresBelow, kindAt, searchesUpAt, constantOrder=True):
    if (semaphoresBelow == 0) == (upsideDown and constantOrder):
        return False
    x, y, z = pos
    step = -1 if upsideDown else 1
    if upsideDown:
        current = signalY - 1 if constantOrder else y - 1
    else:
        current = y + 1
    for _ in range(index + 1, SEARCH_RANGE):
        kind = kindAt((x, current, z))
        if kind == SEMAPHORE_KIND:
            return bool(searchesUpAt((x, current, z))) == bool(ownUpsideDown)
        if kind != POLE:
            return False
        current += step
    return False


def constantOrderOf(blockUpsideDown, flipYellowOrder):
    return not (bool(blockUpsideDown) and bool(flipYellowOrder))


def connect(pos, cachedUpsideDown, kindAt, searchesUpAt, constantOrder=True):
    found = searchSignal(pos, cachedUpsideDown, cachedUpsideDown, kindAt, searchesUpAt, constantOrder)
    if found is not None:
        return found[0], found[1], cachedUpsideDown
    found = searchSignal(pos, not cachedUpsideDown, cachedUpsideDown, kindAt, searchesUpAt, constantOrder)
    if found is not None:
        return found[0], found[1], not cachedUpsideDown
    return None, False, cachedUpsideDown


def facingBoneYaw(facing):
    angle = {"south": 0.0, "west": -90.0, "north": 180.0, "east": 90.0}.get(facing, 0.0) + 180.0
    turned = (-angle) % 360.0
    return turned - 360.0 if turned > 180.0 else turned


def armRaised(state, distant):
    return state == GREEN or (state == YELLOW and not distant)


def isValidState(state):
    return state in (RED, YELLOW, GREEN)


def stateOf(mainState):
    name = str(mainState or "").upper()
    return name if name in STATES else INVALID


def parseState(text):
    try:
        name = str(text).strip()
    except (UnicodeError, ValueError):
        return INVALID
    return name if name in STATES else INVALID


def isStateName(text):
    try:
        return str(text) in STATES
    except (UnicodeError, ValueError):
        return False


def sourceText(state, forSignalTarget):
    if forSignalTarget:
        return state
    return TEXTS["display_source.signal." + state.lower()]


def overrideFrom(sourceIsSignal, line, state):
    ticks = OVERRIDE_TICKS_FROM_SIGNAL if sourceIsSignal else OVERRIDE_TICKS_OTHER
    return state, ticks, int(line) != 0


def lineOptionText(line):
    return TEXTS["display_target.semaphore." + ("distant" if int(line) != 0 else "normal")]


def lookOf(yaw):
    radians = math.radians(float(yaw))
    return -math.sin(radians), math.cos(radians)


def horizontalOf(yaw):
    return ("south", "west", "north", "east")[int(math.floor(float(yaw) / 90.0 + 0.5)) & 3]


def flippedFor(facing, yaw):
    lookX, lookZ = lookOf(yaw)
    stepX, stepZ = STEP[facing]
    return lookZ * stepX - lookX * stepZ < 0


def placedStates(yaw, face=None, simplified=True):
    facing = OPPOSITE[horizontalOf(yaw)]
    return {STATE_FACING: facing, STATE_FLIPPED: flippedFor(facing, yaw),
            STATE_UPSIDE_DOWN: face == 0 and not simplified}


def helperStates(face, yaw, hitAbove=True, simplified=True):
    facing = FACE_NAMES[face] if 0 <= face < len(FACE_NAMES) else None
    if facing not in STEP:
        return None
    return {STATE_FACING: facing, STATE_FLIPPED: flippedFor(facing, yaw), STATE_UPSIDE_DOWN: not hitAbove and not simplified}


def helperTarget(pos, hitAbove, replaceableAt):
    x, y, z = pos
    first = (x, y + 1, z) if hitAbove else (x, y - 1, z)
    if replaceableAt(first):
        return first
    second = (x, y - 1, z) if hitAbove else (x, y + 1, z)
    if replaceableAt(second):
        return second
    return None


def fencesConnect(name, other):
    return name in FENCES and other in FENCES and (name == NETHER_BRICK_FENCE) == (other == NETHER_BRICK_FENCE)


def _fenceBoxes(cell, sides):
    out = []
    for stepX, stepZ in [(0, 0)] + [STEP[side] for side in sides]:
        out.append((cell[0] + (0.0 if stepX < 0 else FENCE_LOW), 0.0, cell[1] + (0.0 if stepZ < 0 else FENCE_LOW),
                    cell[0] + (1.0 if stepX > 0 else FENCE_HIGH), FENCE_COLLISION, cell[1] + (1.0 if stepZ > 0 else FENCE_HIGH)))
    return out


def _leaves(origin, back, box):
    enter, leave, face = 0.0, None, None
    for axis, faces in enumerate(((4, 5), (0, 1), (2, 3))):
        if abs(back[axis]) < 1e-9:
            if not box[axis] <= origin[axis] <= box[axis + 3]:
                return None
            continue
        near, far = sorted(((box[axis] - origin[axis]) / back[axis], (box[axis + 3] - origin[axis]) / back[axis]))
        enter = max(enter, near)
        if leave is None or far < leave:
            leave, face = far, faces[back[axis] > 0]
    return (leave, face) if leave is not None and enter <= leave else None


def colliderSide(hit, look, sidesAt):
    pitch, yaw = math.radians(float(look[0])), math.radians(float(look[1]))
    rise = math.sin(pitch)
    if rise <= 0.0:
        return None
    back = (math.sin(yaw) * math.cos(pitch), rise, -math.cos(yaw) * math.cos(pitch))
    far = min((FENCE_COLLISION - 1.0) / rise, 6.0)
    cells = []
    for index in range(int(far * 5) + 2):
        along = min(index / 5.0, far)
        cell = (int(math.floor(hit[0] + back[0] * along)), int(math.floor(hit[2] + back[2] * along)))
        if cell not in cells:
            cells.append(cell)
    pointed = [side for side, beyond in (("west", hit[0] < FENCE_LOW), ("east", hit[0] > FENCE_HIGH),
                                         ("north", hit[2] < FENCE_LOW), ("south", hit[2] > FENCE_HIGH)) if beyond]
    origin, found = (hit[0], 1.0, hit[2]), []
    for cell in cells:
        sides = sidesAt(*cell)
        if sides is None:
            continue
        for box in _fenceBoxes(cell, list(sides) + (pointed if cell == (0, 0) else [])):
            left = _leaves(origin, back, box)
            if left is not None:
                found.append(left)
    face = max(found)[1] if found else None
    return face if face in (2, 3, 4, 5) else None


def wrenched(states, face, simplified=True):
    clicked = FACE_NAMES[face] if 0 <= face < len(FACE_NAMES) else None
    facing = states.get(STATE_FACING, "south")
    if clicked in STEP:
        if clicked == facing:
            return {STATE_FLIPPED: not bool(states.get(STATE_FLIPPED, False))}
        if clicked == OPPOSITE.get(facing) and not simplified:
            return {STATE_UPSIDE_DOWN: not bool(states.get(STATE_UPSIDE_DOWN, False))}
        return {STATE_FACING: clicked}
    if clicked in ("up", "down"):
        return {STATE_FACING: CLOCKWISE.get(facing, "south")}
    return None


def columnSemaphores(pos, kindAt):
    x, y, z = pos
    out = []
    for step in (-1, 1):
        current = y + step
        for _ in range(SEARCH_RANGE):
            kind = kindAt((x, current, z))
            if kind == SEMAPHORE_KIND:
                out.append((x, current, z))
            elif kind != POLE:
                break
            current += step
    return out
