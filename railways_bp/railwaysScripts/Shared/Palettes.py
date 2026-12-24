# -*- coding: utf-8 -*-

NAMESPACE = "railways"
NETHERITE = "netherite"
COLORS = (
    "netherite", "brown", "maroon", "red", "vermilion", "orange", "granite", "dripstone", "ochrum", "yellow",
    "chartreuse", "olive_green", "lime", "green", "pine_green", "cyan", "sea_green", "turquoise", "light_blue",
    "blue", "royal_blue", "purple", "magenta", "pink", "white", "diorite", "limestone", "light_gray", "tuff", "gray",
    "scorchia", "black",
)
CUBE_STYLES = (
    "riveted_locometal", "slashed_locometal", "brass_wrapped_locometal", "copper_wrapped_locometal",
    "iron_wrapped_locometal", "locometal_vent", "flat_riveted_locometal", "flat_slashed_locometal",
    "plated_locometal", "locometal_pillar", "locometal_smokebox", "wrapped_locometal_smokebox",
    "copper_wrapped_locometal_smokebox", "iron_wrapped_locometal_smokebox", "round_pane_locometal_window",
    "single_pane_locometal_window", "two_pane_locometal_window", "four_pane_locometal_window",
    "hazard_stripes_diagonal_on_black", "hazard_stripes_chevron_on_black", "hazard_stripes_diagonal_on_white",
    "hazard_stripes_chevron_on_white",
)
STYLES = CUBE_STYLES + (
    "locometal_boiler", "brass_wrapped_locometal_boiler", "copper_wrapped_locometal_boiler",
    "iron_wrapped_locometal_boiler",
    "locometal_flywheel",
    "locometal_end_ladder", "locometal_rung_ladder",
    "locometal_trapdoor",
    "hinged_locometal_door", "sliding_locometal_door", "folding_locometal_door",
)


def blockOf(style, color):
    if color == NETHERITE:
        return "%s:%s" % (NAMESPACE, style)
    return "%s:%s_%s" % (NAMESPACE, color, style)


_LOOKUP = dict((blockOf(style, color), (style, color)) for style in STYLES for color in COLORS)
BLOCKS = frozenset(_LOOKUP)
CUBE_BLOCKS = frozenset(blockOf(style, color) for style in CUBE_STYLES for color in COLORS)

WRENCH = "create:wrench"
STATE_FACE = "minecraft:block_face"
STATE_CARDINAL = "minecraft:cardinal_direction"
_CLOCKWISE = {"north": "east", "east": "south", "south": "west", "west": "north"}
_FACE_STYLES = tuple(style for style in CUBE_STYLES if style.endswith(("_pillar", "_smokebox", "_window")))
_STRIPE_STYLES = tuple(style for style in CUBE_STYLES if style.startswith("hazard_stripes_"))
HAZARD_STRIPES = frozenset(blockOf(style, color) for style in _STRIPE_STYLES for color in COLORS)
ORIENTED_BLOCKS = HAZARD_STRIPES | frozenset(blockOf(style, color) for style in _FACE_STYLES for color in COLORS)


def registerCopycatMaterials(ctx):
    from ..CreateSDK.Copycats import limitNamespaceMaterials
    limitNamespaceMaterials(NAMESPACE, CUBE_BLOCKS)


def deployedStates(blockName, face):
    from . import DeployerPlayer
    if blockName in HAZARD_STRIPES:
        return {STATE_CARDINAL: DeployerPlayer.facingOf(int(face))}
    return {STATE_FACE: DeployerPlayer.FACES[int(face)]} if blockName in ORIENTED_BLOCKS else {}


def wrenchedStripes(states, face):
    turned = _CLOCKWISE.get(states.get(STATE_CARDINAL)) if face in (0, 1) else None
    return {STATE_CARDINAL: turned} if turned else None


def styleOf(blockName):
    return _LOOKUP.get(blockName)


def paintedName(blockName, color):
    found = _LOOKUP.get(blockName)
    if found is None or color not in COLORS or found[1] == color:
        return None
    return blockOf(found[0], color)
