# -*- coding: utf-8 -*-

from ..CreateSDK.Log import diagnostic
from ..QuModLibs.Client import clientApi
from ..Shared import PaintPitchers, Repainting
from ..Shared.Paint import PAINT
from .EventListen import listenClientEvent


def _onTryUse(args):
    itemComp = clientApi.GetEngineCompFactory().CreateItem(clientApi.GetLocalPlayerId())
    if Repainting.blocksDrinking(args.get("itemDict"), itemComp.GetOffhandItem()):
        args["cancel"] = True


def registerPitchers(ctx):
    PaintPitchers.registerTanks(ctx)
    listenClientEvent("ClientItemTryUseEvent", _onTryUse)
    if not ctx.hasCapability("fluid_display_items"):
        return
    result = ctx.ext.fluids.registerDisplayItem(PAINT, PaintPitchers.displayItem)
    if not (result or {}).get("ok"):
        diagnostic("paint display item not registered: %s" % (result or {}).get("error"))
