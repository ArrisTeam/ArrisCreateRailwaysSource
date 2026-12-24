# -*- coding: utf-8 -*-

import json
import math

from .Ladders import BLOCKS as LOCOMETAL_LADDERS
from .SmokeStacks import DYE_COLORS, DYES
from .Switches import BLOCKS as SWITCH_BLOCKS

NAMESPACE = "railways"
CONDUCTOR = NAMESPACE + ":conductor"
CAPS = tuple("%s:%s_conductor_cap" % (NAMESPACE, color) for color in DYE_COLORS)
CAP_COLORS = {name: index for index, name in enumerate(CAPS)}
DEFAULT_COLOR = DYE_COLORS.index("blue")
ANDESITE_CASING = "create:andesite_casing"
JOB_REDSTONE_OPERATOR, JOB_TOOLBOX_CARRIER, JOB_REMOTE_CONTROL, JOB_SPY = range(4)
JOBS = 4
FLAG_EVENT = NAMESPACE + ":schedule_flag_%d"
FLAG_GROUP = NAMESPACE + ":schedule_flag_%d"
WRENCH = "create:wrench"
CARVED_PUMPKIN = "minecraft:carved_pumpkin"

HEALTH = 20
ARMOR, TOUGHNESS = 8.0, 8.0
WIDTH, HEIGHT = 0.6, 1.5
EYE_HEIGHT = HEIGHT * 0.76
WRENCH_DAMAGE = 10.0

REACH = (3, 2, 3)
REACH_SQ = REACH[0] ** 2 + REACH[1] ** 2 + REACH[2] ** 2
SEARCH_OFFSETS = tuple((x, y, z) for y in range(-REACH[1], REACH[1]) for x in range(-REACH[0], REACH[0])
                       for z in range(-REACH[2], REACH[2]))
LOOKED_AT_RANGE_SQ = 256
LINE_OF_SIGHT_RANGE = 128
LOOK_COS = 1.0 - 0.017

BUTTONS = frozenset("minecraft:%s" % name for name in (
    "wooden_button", "spruce_button", "birch_button", "jungle_button", "acacia_button", "dark_oak_button",
    "mangrove_button", "cherry_button", "bamboo_button", "crimson_button", "warped_button", "pale_oak_button",
    "stone_button", "polished_blackstone_button"))
SWITCHES = frozenset(SWITCH_BLOCKS)
USABLE = BUTTONS | SWITCHES | frozenset(("minecraft:lever",))
CLIMBABLE = frozenset("minecraft:%s" % name for name in (
    "ladder", "vine", "weeping_vines", "twisting_vines", "cave_vines", "cave_vines_body_with_berries",
    "cave_vines_head_with_berries")) | frozenset("create:%s" % name for name in (
        "andesite_ladder", "brass_ladder", "copper_ladder", "rope", "pulley_magnet")) | LOCOMETAL_LADDERS
PRESS_ITEM = {"newItemName": "minecraft:stick", "newAuxValue": 0, "count": 1}

ARMORED_CAUSES = frozenset(("entity_attack", "projectile", "entity_explosion", "block_explosion", "contact", "lightning",
                            "anvil", "falling_block", "thorns", "stalactite", "ram_attack"))


CAP_KEY = NAMESPACE + ":cap"
CAP_FIELDS = ("userData", "enchantData", "modEnchantData", "customTips", "extraId")


def _plain(value):
    if isinstance(value, dict):
        return {_plain(key): _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    try:
        return value.encode("utf-8") if isinstance(value, unicode) else value
    except NameError:
        return value


def packCap(item):
    kept = {key: item[key] for key in CAP_FIELDS if item.get(key)} if item else None
    if not kept:
        return None
    try:
        return str(json.dumps(kept, sort_keys=True))
    except (TypeError, ValueError):
        return None


def unpackCap(raw, color):
    item = {"newItemName": CAPS[color], "newAuxValue": 0, "count": 1}
    try:
        kept = _plain(json.loads(raw)) if raw else None
    except (TypeError, ValueError):
        kept = None
    if isinstance(kept, dict):
        item.update((key, kept[key]) for key in CAP_FIELDS if kept.get(key))
        for key in ("enchantData", "modEnchantData"):
            if isinstance(item.get(key), list):
                item[key] = [tuple(entry) if isinstance(entry, list) else entry for entry in item[key]]
    return item


def flagSkin(holding, color):
    if not holding:
        return 0
    color = color if isinstance(color, int) and 0 <= color < len(CAPS) else DEFAULT_COLOR
    return 1 + color


def capColor(itemName):
    return CAP_COLORS.get(itemName)


def canReach(blockPos, footPos):
    dx = blockPos[0] + 0.5 - footPos[0]
    dy = blockPos[1] + 0.5 - footPos[1]
    dz = blockPos[2] + 0.5 - footPos[2]
    return dx * dx + dy * dy + dz * dz <= REACH_SQ


def viewVector(pitch, yaw):
    p, y = math.radians(float(pitch)), math.radians(-float(yaw))
    return math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)


def isLookingAt(view, eye, target):
    d = [target[i] - eye[i] for i in range(3)]
    length = math.sqrt(sum(v * v for v in d))
    norm = math.sqrt(sum(v * v for v in view))
    if length < 1e-9 or norm < 1e-9:
        return False
    return sum(view[i] * d[i] for i in range(3)) / (length * norm) > LOOK_COS


def helmetAllows(helmetName, conductorColor):
    if not helmetName:
        return True
    cap = capColor(helmetName)
    if cap is not None:
        return cap == conductorColor
    return helmetName != CARVED_PUMPKIN


def damageAfterArmor(damage):
    damage = float(damage)
    toughness = 2.0 + TOUGHNESS / 4.0
    absorbed = min(max(ARMOR - damage / toughness, ARMOR * 0.2), 20.0)
    return damage * (1.0 - absorbed / 25.0)


def hurtDamage(damage, cause, attackerItem):
    if attackerItem == WRENCH and cause == "entity_attack":
        damage = WRENCH_DAMAGE
    return damageAfterArmor(damage) if cause in ARMORED_CAUSES else float(damage)


def interaction(itemName, health, maxHealth):
    if itemName in DYES:
        return "dye", DYES[itemName]
    if itemName == ANDESITE_CASING and health < maxHealth:
        return "heal", None
    return None
