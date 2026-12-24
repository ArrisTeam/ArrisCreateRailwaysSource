# -*- coding: utf-8 -*-

from .SmokeStacks import DYE_COLORS, DYES

TOOLBOXES = tuple("create:%s_toolbox" % color for color in DYE_COLORS)
TOOLBOX_COLORS = {name: index for index, name in enumerate(TOOLBOXES)}
ANDESITE_CASING = "create:andesite_casing"
LEAD = "minecraft:lead"
EMPTY_ITEMS = frozenset((None, "", "minecraft:air"))

EQUIP, TAKE_BACK, OPEN = "equip", "take_back", "open"

FOLLOW_INTERVAL = 10
FOLLOW_DISTANCE_SQ = 4 * 4
FOLLOW_SPEED = 1.25

LID_ANGLE = 60.0
LID_STEP = 0.2
DRAWER_STEP = 0.175

ATTR_COLOR = "railways_toolbox_color"
ATTR_OPEN = "railways_toolbox_open"


def isToolbox(itemName):
    return itemName in TOOLBOX_COLORS


def colorOf(itemName):
    return TOOLBOX_COLORS.get(itemName, -1)


def interaction(job, carrying, itemName, shifting, defaultJob):
    if itemName in DYES or itemName in (ANDESITE_CASING, LEAD):
        return None
    if not carrying:
        return EQUIP if isToolbox(itemName) and job == defaultJob else None
    if shifting and itemName in EMPTY_ITEMS:
        return TAKE_BACK
    return OPEN


def shouldFollow(distanceSq):
    return distanceSq > FOLLOW_DISTANCE_SQ


def chaseLid(value, opened):
    target = 1.0 if opened else 0.0
    return value + max(-LID_STEP, min(LID_STEP, target - value))
