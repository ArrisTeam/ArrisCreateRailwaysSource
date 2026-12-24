# -*- coding: utf-8 -*-

import math
from collections import OrderedDict

from . import Palettes, SmokeStacks

NAMESPACE = "railways"
LEFT_ALT = "18"
MIN_SLOTS = 8
SLOT_SPACING = 5.0
OPEN_TICKS = 10.0
OPEN_SLIDE = 10.0
TITLE_OFFSET = -80.0
TIP_FROM_BOTTOM = 68.0
POINT_MIN_SQR, POINT_MAX_SQR = 25.0, 10000.0
SCROLL_SQR = 150.0
SCROLL_TRIES = 10

PALETTE_CATEGORIES = (
    ("base", ("riveted_locometal", "slashed_locometal", "locometal_vent", "flat_riveted_locometal",
              "flat_slashed_locometal", "plated_locometal", "locometal_pillar", "locometal_smokebox")),
    ("wrapped_brass", ("brass_wrapped_locometal", "wrapped_locometal_smokebox")),
    ("wrapped_copper", ("copper_wrapped_locometal", "copper_wrapped_locometal_smokebox")),
    ("wrapped_iron", ("iron_wrapped_locometal", "iron_wrapped_locometal_smokebox")),
    ("windows", ("round_pane_locometal_window", "single_pane_locometal_window", "two_pane_locometal_window",
                 "four_pane_locometal_window")),
    ("hazard_stripes_black", ("hazard_stripes_diagonal_on_black", "hazard_stripes_chevron_on_black")),
    ("hazard_stripes_white", ("hazard_stripes_diagonal_on_white", "hazard_stripes_chevron_on_white")),
    ("doors", ("hinged_locometal_door", "sliding_locometal_door", "folding_locometal_door")),
    ("ladders", ("locometal_end_ladder", "locometal_rung_ladder")),
)
HEADSTOCK_GROUPS = (
    ("wooden_headstocks", ("wooden_headstock", "wooden_headstock_buffer", "wooden_headstock_link_and_pin",
                           "wooden_headstock_link_and_pin_linkless", "wooden_headstock_knuckle_coupler",
                           "wooden_headstock_split_knuckle_coupler", "wooden_headstock_screwlink_coupler")),
    ("copycat_headstocks", ("copycat_headstock", "copycat_headstock_buffer", "copycat_headstock_link_and_pin",
                            "copycat_headstock_link_and_pin_linkless", "copycat_headstock_knuckle_coupler",
                            "copycat_headstock_split_knuckle_coupler", "copycat_headstock_screwlink_coupler")),
    ("deco_couplers", ("link_and_pin", "link_and_pin_linkless", "knuckle_coupler", "split_knuckle_coupler",
                       "screwlink_coupler")),
)


def _buildGroups():
    groups = OrderedDict()
    for color in Palettes.COLORS:
        for category, styles in PALETTE_CATEGORIES:
            groups["palettes/cycle_groups/%s/%s" % (color, category)] = tuple(Palettes.blockOf(s, color) for s in styles)
    for variant, _, _ in SmokeStacks.VARIABLE:
        groups["%s_stack" % variant] = tuple(SmokeStacks.baseName(variant, style) for style in SmokeStacks.STYLES)
    for key, names in HEADSTOCK_GROUPS:
        groups[key] = tuple("%s:%s" % (NAMESPACE, name) for name in names)
    return groups


GROUPS = _buildGroups()
_GROUP_OF = dict((item, key) for key, members in GROUPS.items() if len(members) > 1 for item in members)
ITEMS = frozenset(_GROUP_OF)


def groupOf(itemName):
    return _GROUP_OF.get(itemName)


def membersOf(group):
    return GROUPS.get(group, ())


def titleKey(group):
    return "tag.item.%s.%s" % (NAMESPACE, group.replace("/", "."))


def canSwap(heldName, target):
    if not heldName or not target:
        return False
    return heldName == target or (groupOf(heldName) is not None and groupOf(heldName) == groupOf(target))


def swapped(item, target):
    out = {"newItemName": target, "newAuxValue": 0, "count": int(item.get("count") or 1)}
    if item.get("userData"):
        out["userData"] = item["userData"]
    return out


def slotCount(size):
    return max(MIN_SLOTS, int(size))


def openProgress(seconds):
    return min(1.0, max(0.0, seconds * 20.0 / OPEN_TICKS))


def pointedSlot(dx, dy, count):
    if not POINT_MIN_SQR < dx * dx + dy * dy < POINT_MAX_SQR:
        return None
    step = 360.0 / count
    degrees = int(math.floor(math.degrees(math.atan2(dy, dx)) + 360 + 180 - (90 - 1.5 * step))) % 360
    return int(degrees // step)


def scrolledSlot(slot, delta, count, size):
    slot = (slot - delta) % count
    for _ in range(SCROLL_TRIES):
        if slot < size:
            break
        slot = (slot - delta) % count
    return slot


def slotOffset(index, count, progress=1.0):
    step = 360.0 / count
    theta = math.radians(index * step - step)
    radius = SLOT_SPACING * count - OPEN_SLIDE * (1.0 - progress) ** 2
    return radius * math.sin(theta), -radius * math.cos(theta)
