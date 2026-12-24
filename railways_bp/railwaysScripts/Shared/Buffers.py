# -*- coding: utf-8 -*-

from .SmokeStacks import DYE_COLORS, DYES

BIG_BUFFER = "railways:big_buffer"
SMALL_BUFFER = "railways:small_buffer"
COUPLERS = tuple("railways:" + name for name in ("link_and_pin", "link_and_pin_linkless", "knuckle_coupler",
                                                 "split_knuckle_coupler", "screwlink_coupler"))
HEADSTOCK_STYLES = ("headstock", "headstock_buffer", "headstock_link_and_pin", "headstock_link_and_pin_linkless",
                    "headstock_knuckle_coupler", "headstock_split_knuckle_coupler", "headstock_screwlink_coupler")
WOODEN_HEADSTOCKS = tuple("railways:wooden_" + style for style in HEADSTOCK_STYLES)
HEADSTOCKS = frozenset(WOODEN_HEADSTOCKS)
ALL = frozenset((BIG_BUFFER, SMALL_BUFFER) + COUPLERS + WOODEN_HEADSTOCKS)
DYEABLE = ALL - {WOODEN_HEADSTOCKS[0]}
PACKED_COLOR_BLOCKS = DYEABLE & HEADSTOCKS
COPYCAT_HEADSTOCKS = tuple("railways:copycat_" + style for style in HEADSTOCK_STYLES)
_COPYCATS = frozenset(COPYCAT_HEADSTOCKS)
UPSIDE_DOWN_BLOCKS = HEADSTOCKS | _COPYCATS
PLACED = ALL | _COPYCATS
PICKAXE_OR_AXE = ALL - frozenset(COUPLERS)

STATE_FACING = "minecraft:cardinal_direction"
STATE_UPSIDE_DOWN = "railways:upside_down"
STATE_DYED = "railways:dyed"
STATE_COLOR = "railways:color"
STATE_PLANKS = "railways:planks"
HORIZONTAL = ("north", "south", "west", "east")
COPYCAT_SHAPE_STATES = ((STATE_UPSIDE_DOWN, (False, True)), (STATE_FACING, HORIZONTAL))


def shapeOptions(ctx):
    options = {"states": COPYCAT_SHAPE_STATES}
    if ctx.hasCapability("copycat_build_only_shapes"):
        options["buildOnly"] = True
    return options


FACE_NAMES = ("down", "up", "north", "south", "west", "east")
_OPPOSITE = {"north": "south", "south": "north", "west": "east", "east": "west"}
_CLOCKWISE = {"north": "east", "east": "south", "south": "west", "west": "north"}
WRENCH = "create:wrench"

PLANKS = ("spruce", "oak", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "bamboo", "crimson", "warped",
          "pale_oak")
PLANKS_ITEMS = dict(("minecraft:%s_planks" % name, name) for name in PLANKS)
_PACKED_VALUES = 9
_PACKED_OFFSET = _PACKED_VALUES - 1


def colorValues(blockName):
    return list(range(_PACKED_VALUES if blockName in PACKED_COLOR_BLOCKS else len(DYE_COLORS)))


def colorOf(blockName, states):
    value = int(states.get(STATE_COLOR) or 0)
    if states.get(STATE_DYED):
        return value
    if blockName in PACKED_COLOR_BLOCKS and 0 < value < _PACKED_OFFSET:
        return value + _PACKED_OFFSET
    return -1


def colorStates(blockName, color):
    if color < 0:
        return {STATE_DYED: False, STATE_COLOR: 0}
    if blockName in PACKED_COLOR_BLOCKS and color >= _PACKED_VALUES:
        return {STATE_DYED: False, STATE_COLOR: color - _PACKED_OFFSET}
    return {STATE_DYED: True, STATE_COLOR: color}


def wrenchChange(blockName, states, face):
    if blockName not in ALL:
        return None
    if face in (0, 1):
        facing = states.get(STATE_FACING)
        if facing not in _CLOCKWISE:
            return None
        turned = dict(states)
        turned[STATE_FACING] = _CLOCKWISE[facing]
        return blockName, turned
    if blockName in COUPLERS:
        return COUPLERS[(COUPLERS.index(blockName) + 1) % len(COUPLERS)], dict(states)
    return None

def placedStates(blockName, face, playerFacing, clickY):
    clicked = FACE_NAMES[face] if 0 <= face < len(FACE_NAMES) else "up"
    facing = clicked if clicked in _OPPOSITE else _OPPOSITE.get(playerFacing, "north")
    states = {STATE_FACING: facing}
    if blockName in UPSIDE_DOWN_BLOCKS:
        states[STATE_UPSIDE_DOWN] = clicked in _OPPOSITE and float(clickY) < 0.5
    return states


def claimsUse(blockName, itemName):
    if itemName in DYES:
        return blockName in DYEABLE
    return itemName in PLANKS_ITEMS and blockName in HEADSTOCKS


def useChange(blockName, itemName, states):
    if blockName not in ALL:
        return None
    planks = PLANKS_ITEMS.get(itemName) if blockName in HEADSTOCKS else None
    if planks is not None and states.get(STATE_PLANKS, PLANKS[0]) != planks:
        return {STATE_PLANKS: planks}
    color = DYES.get(itemName) if blockName in DYEABLE else None
    if color is None or colorOf(blockName, states) == color:
        return None
    return colorStates(blockName, color)


def effectBlockOf(blockName, change):
    if STATE_PLANKS in change:
        return "minecraft:%s_planks" % change[STATE_PLANKS]
    return "minecraft:%s_wool" % DYE_COLORS[colorOf(blockName, change)]
