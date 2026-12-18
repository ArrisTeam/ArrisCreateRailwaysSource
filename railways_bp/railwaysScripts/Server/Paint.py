# -*- coding: utf-8 -*-

from ..CreateSDK.Log import diagnostic
from ..Shared.Paint import PAINT, TEXTURE, tint


def registerPaint(ctx):
    result = ctx.ext.fluids.register(PAINT, texture=TEXTURE, alpha=1.0, translucent=False, tintCallback=tint)
    if not (result or {}).get("ok"):
        diagnostic("paint fluid not registered: %s" % (result or {}).get("error"))
