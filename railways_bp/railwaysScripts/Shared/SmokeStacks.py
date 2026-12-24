# -*- coding: utf-8 -*-

from . import DeployerPlayer

NAMESPACE = "railways"
STYLES = ("steel", "brass_cap_steel", "copper_cap_steel", "iron_cap_steel", "brass", "copper_cap_brass", "iron_cap_brass",
          "copper", "brass_cap_copper", "iron_cap_copper")
DEFAULT_STYLE = "steel"
SINGLE, DOUBLE, SEGMENT = "single", "double", "segment"
STANDARD_PARTS = (SINGLE, DOUBLE, SEGMENT)
NO_HALF_PARTS = (DOUBLE, SEGMENT)
VARIABLE = (
    ("long", "axis", STANDARD_PARTS),
    ("coalburner", "none", STANDARD_PARTS),
    ("oilburner", "none", STANDARD_PARTS),
    ("streamlined", "facing", STANDARD_PARTS),
    ("woodburner", "none", NO_HALF_PARTS),
)
CABOOSE = NAMESPACE + ":smokestack_caboosestyle"
DIESEL = NAMESPACE + ":smokestack_diesel"
STATE_PART = NAMESPACE + ":part"
STATE_ENABLED = NAMESPACE + ":enabled"
STATE_POWERED = NAMESPACE + ":powered"
STATE_CARDINAL = "minecraft:cardinal_direction"
STATE_FACE = "minecraft:block_face"
WRENCH = "create:wrench"
MAX_GROWTH = 7


def baseName(variant, style):
    if style == DEFAULT_STYLE:
        return "%s:smokestack_%s" % (NAMESPACE, variant)
    return "%s:smokestack_%s_%s" % (NAMESPACE, variant, style)


def extensionName(variant, style):
    if style == DEFAULT_STYLE:
        return "%s:smokestack_%s_extension" % (NAMESPACE, variant)
    return "%s:smokestack_%s_extension_%s" % (NAMESPACE, variant, style)


_PARTS = dict((variant, parts) for variant, _, parts in VARIABLE)
_INFO = {}
for _variant, _, _ in VARIABLE:
    for _style in STYLES:
        _INFO[baseName(_variant, _style)] = (_variant, _style, False)
        _INFO[extensionName(_variant, _style)] = (_variant, _style, True)
BASES = frozenset(name for name, (_, _, extension) in _INFO.items() if not extension)
EXTENSIONS = frozenset(name for name, (_, _, extension) in _INFO.items() if extension)
TOGGLEABLE = BASES | frozenset((CABOOSE, DIESEL))
ALL = BASES | EXTENSIONS | frozenset((CABOOSE, DIESEL))
VARIABLE_STACKS = BASES | EXTENSIONS


def info(blockName):
    return _INFO.get(blockName)


def partsOf(variant):
    return _PARTS[variant]


def isFullHeight(part):
    return part in (DOUBLE, SEGMENT)


def itemOf(blockName):
    found = _INFO.get(blockName)
    return baseName(found[0], found[1]) if found else None


def sameVariant(blockName, variant):
    found = _INFO.get(blockName)
    return found is not None and found[0] == variant


_CLOCKWISE = {
    "x": {"up": "north", "north": "down", "down": "south", "south": "up"},
    "y": {"north": "east", "east": "south", "south": "west", "west": "north"},
    "z": {"up": "east", "east": "down", "down": "west", "west": "up"},
}
_FACE_AXES = ("y", "y", "z", "z", "x", "x")


def wrenched(blockName, states, face):
    axis, key = ("y", STATE_CARDINAL) if blockName != DIESEL else (_FACE_AXES[face if 0 <= face < 6 else 1], STATE_FACE)
    turned = _CLOCKWISE[axis].get((states or {}).get(key))
    return {key: turned} if turned else None


def wrenchShrinks(blockName, part, clickY):
    found = _INFO.get(blockName)
    return found is not None and _PARTS[found[0]][0] == SINGLE and part != SINGLE and clickY >= 0.5


def deployerStates(blockName, face):
    if blockName == DIESEL:
        return {STATE_FACE: DeployerPlayer.FACES[face]}
    return {STATE_CARDINAL: DeployerPlayer.facingOf(face)}


def growPlan(basePart, variant, column):
    if basePart == SINGLE:
        return "base", None
    for index in range(MAX_GROWTH):
        if index >= len(column):
            return None
        name, part, replaceable = column[index]
        found = _INFO.get(name)
        if found is not None and found[2] and found[0] == variant:
            if part == SINGLE:
                return "double", index
            continue
        if not replaceable:
            return None
        return "place", index
    return None


def growPitch(action, index):
    if action == "base":
        return 2 ** (1 / 12.0)
    if action == "double":
        return 2 ** (-(index * 2) / 12.0)
    return 2 ** (-(index * 2 - 1) / 12.0)


DYE_COLORS = ("white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray", "cyan", "purple",
              "blue", "brown", "green", "red", "black")
DYES = dict(("minecraft:%s_dye" % name, index) for index, name in enumerate(DYE_COLORS))
SOUL_BLOCKS = frozenset(("minecraft:soul_sand", "minecraft:soul_soil"))
DYE_NAMES = ("白色", "橙色", "品红色", "淡蓝色", "黄色", "黄绿色", "粉红色", "灰色", "淡灰色", "青色", "紫色", "蓝色", "棕色", "绿色",
             "红色", "黑色")


def goggleRows(color, soul):
    if soul and not 0 <= color < len(DYE_NAMES):
        return [{"label": "", "value": "样式：灵魂"}]
    return [{"label": "", "value": "颜色：" + DYE_NAMES[color if 0 <= color < len(DYE_NAMES) else -1]}]


def stackHeight(basePart, above):
    if basePart == SINGLE:
        return 0
    if basePart == DOUBLE:
        return 1
    height = 1
    for part in above[:12]:
        if part == SINGLE:
            return height + 1
        if part == DOUBLE:
            return height + 2
        height += 2
    return height


def heightOffset(height):
    return height // 2 + (0.5 if height % 2 == 1 else 0.0)


_DEFAULT_SPREAD = (0.3, 2.0, 0.3)
_EMISSION = {
    "caboosestyle": (10 / 16.0,) + _DEFAULT_SPREAD,
    "long": (10 / 16.0,) + _DEFAULT_SPREAD,
    "coalburner": (1.0,) + _DEFAULT_SPREAD,
    "oilburner": (0.4, 0.2, 0.2, 0.2),
    "streamlined": (0.2, 0.25, 0.2, 0.25),
    "woodburner": (12 / 16.0 - 0.5,) + _DEFAULT_SPREAD,
}
SMOKING = BASES | frozenset((CABOOSE,))
SMOKE_DEFAULT, SMOKE_SOUL = 0, 1


def emissionOf(blockName):
    if blockName == CABOOSE:
        return _EMISSION["caboosestyle"]
    found = _INFO.get(blockName)
    if found is None or found[2]:
        return None
    return _EMISSION[found[0]]


def smokeColumn(color, soul):
    if 0 <= color < len(DYE_COLORS):
        return 2 + color
    return SMOKE_SOUL if soul else SMOKE_DEFAULT


FACES = ("down", "up", "north", "south", "west", "east")
_FAN_ROTATION = {"down": (180, 0), "up": (0, 0), "north": (90, 0), "south": (90, 180), "west": (90, 270), "east": (90, 90)}
FAN_RPM = 32.0


def faceIndex(face):
    return FACES.index(face) if face in FACES else 1


def fanQuat(faceIndexValue):
    import math
    xRot, yRot = _FAN_ROTATION[FACES[faceIndexValue if 0 <= faceIndexValue < 6 else 1]]
    sx, cx = math.sin(math.radians(-xRot) / 2), math.cos(math.radians(-xRot) / 2)
    sy, cy = math.sin(math.radians(-yRot) / 2), math.cos(math.radians(-yRot) / 2)
    return cy * sx, sy * cx, -sy * sx, cy * cx


def contraptionFanRpm(chanceTarget):
    return 112.0 / (1 + 2 ** (-16 * chanceTarget + 10)) + 48
