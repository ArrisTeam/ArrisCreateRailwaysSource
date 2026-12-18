# -*- coding: utf-8 -*-

LANG_KEY = "create.sliding_door.mode"
MODE_KEYS = ("normal", "manual", "special", "special_inverted")
TITLE = "开启模式"
NAMES = ("兼容", "手动", "自动", "反转自动")
ICON_DIR = "textures/railways/gui/door_modes/"
ICONS = tuple(ICON_DIR + key for key in MODE_KEYS)


def registerDoorModes(ctx):
    from ..CreateSDK.SlidingDoors import enableDoorModes
    enableDoorModes(TITLE, NAMES, ICONS)
