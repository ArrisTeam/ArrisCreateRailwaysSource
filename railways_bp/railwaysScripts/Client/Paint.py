# -*- coding: utf-8 -*-

from ..CreateSDK.Log import diagnostic
from ..QuModLibs.Client import clientApi, levelId
from ..Shared.Paint import COLORS, LANG_PREFIX, PAINT, TEXTURE, tint


def _report(what, result):
    if not (result or {}).get("ok"):
        diagnostic("paint %s not registered: %s" % (what, (result or {}).get("error")))


def _utf8(text):
    return text if isinstance(text, str) else text.encode("utf-8")


def registerPaint(ctx):
    _report("fluid", ctx.ext.fluids.register(PAINT, texture=TEXTURE, alpha=1.0, translucent=False, tintCallback=tint))
    if not ctx.hasCapability("fluid_display_names"):
        return
    game = clientApi.GetEngineCompFactory().CreateGame(levelId)
    names = {aux: _utf8(game.GetChinese("%s.%s" % (LANG_PREFIX, name))) for name, aux, _ in COLORS}
    _report("names", ctx.ext.fluids.registerDisplayName(PAINT, _utf8(game.GetChinese(LANG_PREFIX)),
                                                         auxFormatter=names.get))
