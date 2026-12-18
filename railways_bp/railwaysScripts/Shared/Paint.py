# -*- coding: utf-8 -*-

PAINT = "railways:paint"
TEXTURE = "textures/railways/fluid/paint_still"
LANG_PREFIX = "fluid.railways.paint"

COLORS = (
    ("brown", 12, 0x564239),
    ("maroon", 16, 0x732232),
    ("red", 14, 0x953340),
    ("vermilion", 29, 0xAD4847),
    ("orange", 1, 0xC75E4E),
    ("granite", 17, 0xA56D54),
    ("dripstone", 18, 0x95735C),
    ("ochrum", 19, 0xAF8C54),
    ("yellow", 4, 0xD39A4A),
    ("chartreuse", 20, 0x7FAF4A),
    ("olive_green", 30, 0x49733A),
    ("lime", 5, 0x3E882A),
    ("green", 13, 0x1A7537),
    ("pine_green", 21, 0x0E5331),
    ("cyan", 9, 0x1B6557),
    ("sea_green", 31, 0x2B5E65),
    ("turquoise", 22, 0x19827F),
    ("light_blue", 3, 0x50A5C0),
    ("blue", 11, 0x43607E),
    ("royal_blue", 23, 0x373C69),
    ("purple", 10, 0x673F95),
    ("magenta", 2, 0xAC3673),
    ("pink", 6, 0xDD6995),
    ("white", 0, 0xE6E6EE),
    ("diorite", 24, 0xBFC0C4),
    ("limestone", 25, 0xD1CCBE),
    ("light_gray", 8, 0x979796),
    ("tuff", 26, 0x767670),
    ("gray", 7, 0x545455),
    ("scorchia", 27, 0x28302F),
    ("black", 15, 0x282930),
)
AUX = {name: aux for name, aux, _ in COLORS}
_TINTS = {aux: color for _, aux, color in COLORS}
_NAMES = {aux: name for name, aux, _ in COLORS}


def tint(fluidData):
    return _TINTS.get(fluidData.get("aux", 0), 0)


def colorName(aux):
    return _NAMES.get(aux)
