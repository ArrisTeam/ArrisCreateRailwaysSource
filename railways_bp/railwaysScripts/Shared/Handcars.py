# -*- coding: utf-8 -*-

ITEM = "railways:handcar"
BLOCK = "railways:handcar"
STYLE = "railways:handcar"
CYCLE_GROUP = "railways:handcar_cycle_group"
VISUAL = "railways:handcar_visual"
TAG = "railways:handcar"
SEAT = "create:red_seat"
EAST = 5
TITLE = "人力轨道车"

SMALL = "create:small"
WHEEL_RADIUS = 13.0 / 16.0
WHEEL_SPACING = 2.0
CONNECTOR = (7.0 / 32.0, 8.0 / 32.0)
TRACK_TYPES = frozenset(("create:standard", "railways:universal"))

SPEED_FACTOR = 0.5
TURN_FACTOR = 0.75
HUNGER = 0.01
EXTENDO_GRIP = "create:extendo_grip"
EXHAUSTION_CAP = 40.0

BLOCKS = (((0, 0, 0), BLOCK, 0, None), ((1, 0, 0), SEAT, 0, None))
BOXES = (
    ((0, 0, 0), (0.0, 0.0, 0.0), (1.0, 6.0 / 16.0, 1.0)),
    ((0, 0, 0), (-1.0, 0.0, 0.0), (1.0, 4.0 / 16.0, 1.0)),
    ((1, 0, 0), (0.0, 0.0, 0.0), (1.0, 0.5, 1.0)),
)

COGS_SOUND = "railways.handcar_cogs"
PLACE_SOUND = "create.controller_click"
PICKUP_SOUND = "create.wrench_remove"
TOOLTIP = "使用扳手右击以拾取。"


def canPlaceOn(trackType):
    return trackType in TRACK_TYPES


def anchorOf(trackPos):
    return int(trackPos[0]), int(trackPos[1]) + 1, int(trackPos[2])


def exhaustion(speed, carriedItem, multiplier=HUNGER):
    if carriedItem == EXTENDO_GRIP:
        return 0.0
    return abs(float(speed)) * multiplier


def registerHandcarBogey(ctx):
    from ..CreateSDK.BogeyStyleFamily import addBogeyBlock, addStyle

    addBogeyBlock(BLOCK, SMALL, WHEEL_RADIUS, wheelSpacing=WHEEL_SPACING, connector=CONNECTOR, defaultStyle=STYLE)
    addStyle(STYLE, CYCLE_GROUP, {SMALL: BLOCK}, trainVisual=VISUAL, displayName=TITLE)
