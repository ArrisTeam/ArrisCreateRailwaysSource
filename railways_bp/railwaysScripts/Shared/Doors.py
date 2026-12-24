# -*- coding: utf-8 -*-

from . import Palettes

KINDS = (("sliding_locometal_door", False), ("folding_locometal_door", True))
STATE_WINDOWED = "railways:windowed"
TOP_SUFFIX = "_top"
WRENCH = "create:wrench"
MAIN_DOOR = "create:train_door"
MODE_COUNT = 4
CLIPBOARD_KEYS = ("SlidingDoorMode",)

FOLDS = dict((Palettes.blockOf(kind, color), folds) for kind, folds in KINDS for color in Palettes.COLORS)
LOWER_BLOCKS = frozenset(FOLDS)
TOP_OF = dict((name, name + TOP_SUFFIX) for name in LOWER_BLOCKS)
LOWER_OF = dict((top, name) for name, top in TOP_OF.items())


def actorEntity(lowerName):
    namespace, short = lowerName.split(":", 1)
    return "%s:contraption_%s" % (namespace, short)


def isDoor(blockName):
    return blockName in LOWER_BLOCKS or blockName in LOWER_OF


def clipboardValue(mode):
    return {CLIPBOARD_KEYS[0]: {"Value": int(mode), "Row": 0}}


def clipboardMode(values):
    entry = (values or {}).get(CLIPBOARD_KEYS[0])
    if not isinstance(entry, dict) or "Row" not in entry or isinstance(entry.get("Value"), bool):
        return None
    if not isinstance(entry.get("Value"), (int, float)) or entry["Value"] != entry["Value"]:
        return None
    return int(max(0, min(MODE_COUNT - 1, entry["Value"])))


def paintTarget(pos, blockName):
    if blockName in LOWER_OF:
        return (pos[0], pos[1] - 1, pos[2]), LOWER_OF[blockName]
    return tuple(pos), blockName


def registerDoors(ctx):
    from ..CreateSDK.DecorationConfig import BLOCK_BEHAVIOURS, BLOCK_COMPONENTS
    from ..CreateSDK.SlidingDoors import addDoor
    components, behaviours = BLOCK_COMPONENTS[MAIN_DOOR], BLOCK_BEHAVIOURS.get(MAIN_DOOR, [])
    for name in sorted(LOWER_BLOCKS):
        ctx.ext.registerBlock(name, components=list(components), behaviours=list(behaviours))
        addDoor(name, TOP_OF[name], FOLDS[name], actorEntity=actorEntity(name), variantState=STATE_WINDOWED)
