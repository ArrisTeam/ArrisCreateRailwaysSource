# -*- coding: utf-8 -*-

from ..Shared import Doors


def registerDoorClipboardClient(ctx):
    if ctx.hasCapability("door_mode_clipboard"):
        return
    for name in sorted(Doors.LOWER_BLOCKS):
        ctx.ext.clipboard.registerSettings(name, Doors.CLIPBOARD_KEYS)
