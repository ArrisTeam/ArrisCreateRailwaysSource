# -*- coding: utf-8 -*-

from .Paint import COLORS, PAINT

EMPTY = "railways:empty_paint_pitcher"
SANDY = "railways:sandy_paint_pitcher"
WATER = "minecraft:water"
MAX_LEVELS = 32
FLUID_PER_LEVEL = 125
CAPACITY = MAX_LEVELS * FLUID_PER_LEVEL
LEVEL_KEY = "FillLevel"
TIPS_KEY = "ItemCustomTips"
_INT_TAG = 3
_STRING_TAG = 8
LEVEL_TEXT = "颜料含量：%d / %d"
LEVEL_LINE = "§7" + LEVEL_TEXT
TIP_PREFIX = "%name%%category%\n"

PITCHERS = {aux: "railways:%s_paint_pitcher" % name for name, aux, _ in COLORS}
_PAINT_AUX = {item: aux for aux, item in PITCHERS.items()}
FILLED = tuple(PITCHERS[aux] for _, aux, _ in COLORS) + (SANDY,)
ALL = (EMPTY,) + FILLED


def fluidOf(itemName):
    if itemName == SANDY:
        return WATER, 0
    aux = _PAINT_AUX.get(itemName)
    return (PAINT, aux) if aux is not None else None


def pitcherFor(fluid, aux):
    if fluid == WATER:
        return SANDY if aux == 0 else None
    if fluid == PAINT:
        return PITCHERS.get(aux)
    return None


def levelsOf(itemDict):
    if fluidOf(itemDict.get("newItemName")) is None:
        return 0
    entry = (itemDict.get("userData") or {}).get(LEVEL_KEY)
    value = entry.get("__value__") if isinstance(entry, dict) else entry
    if isinstance(value, bool):
        return MAX_LEVELS
    try:
        levels = int(value)
    except (TypeError, ValueError):
        return MAX_LEVELS
    return max(1, min(MAX_LEVELS, levels))


def tipOf(levels):
    return TIP_PREFIX + LEVEL_LINE % (levels, MAX_LEVELS)


def definitionTip():
    return LEVEL_LINE % (MAX_LEVELS, MAX_LEVELS)


def read(itemDict):
    fluid = fluidOf(itemDict.get("newItemName"))
    if fluid is None:
        return "", 0, 0
    return fluid[0], levelsOf(itemDict) * FLUID_PER_LEVEL, fluid[1]


def write(itemDict, fluid, amount, aux):
    levels = min(MAX_LEVELS, max(0, int(amount)) // FLUID_PER_LEVEL)
    target = pitcherFor(fluid, aux) if levels > 0 else EMPTY
    if target is None:
        return None
    userData = dict(itemDict.get("userData") or {})
    userData.pop(LEVEL_KEY, None)
    userData.pop(TIPS_KEY, None)
    itemDict.pop("customTips", None)
    if levels > 0:
        tip = tipOf(levels)
        userData[LEVEL_KEY] = {"__type__": _INT_TAG, "__value__": levels}
        userData[TIPS_KEY] = {"__type__": _STRING_TAG, "__value__": tip}
        itemDict["customTips"] = tip
    itemDict["newItemName"] = target
    itemDict["newAuxValue"] = 0
    if userData:
        itemDict["userData"] = userData
    else:
        itemDict.pop("userData", None)
    return itemDict


def accepts(fluid, aux):
    return pitcherFor(fluid, aux) is not None


def displayItem(aux):
    item = PITCHERS.get(aux)
    return (item, 0) if item else None


def registerTanks(ctx):
    from ..CreateSDK.Log import diagnostic

    extra = {"unit": FLUID_PER_LEVEL} if ctx.hasCapability("item_fluid_tank_units") else {}
    for name in ALL:
        result = ctx.ext.fluids.registerItemTank(name, CAPACITY, read, write, accepts=accepts, **extra)
        if not (result or {}).get("ok"):
            diagnostic("paint pitcher %s not registered: %s" % (name, (result or {}).get("error")))
