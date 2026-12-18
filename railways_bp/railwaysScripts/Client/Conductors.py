# -*- coding: utf-8 -*-

from ..CreateSDK.ClientInteractions import registerBlockUseInterceptor
from ..QuModLibs.Client import clientApi
from ..Shared import Conductors


def registerConductorsClient(ctx):
    registerBlockUseInterceptor(_claims)


def _claims(args):
    if args.get("blockName") != Conductors.ANDESITE_CASING:
        return False
    held = clientApi.GetEngineCompFactory().CreateItem(clientApi.GetLocalPlayerId()).GetCarriedItem()
    return bool(held) and held.get("count", 0) > 0 and Conductors.capColor(held.get("newItemName") or "") is not None
