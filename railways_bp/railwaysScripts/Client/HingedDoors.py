# -*- coding: utf-8 -*-

from ..CreateSDK.ClientInteractions import isShifting, registerBlockUseInterceptor
from ..QuModLibs.Client import clientApi
from ..Shared import HingedDoors


def registerHingedDoorsClient(ctx):
    registerBlockUseInterceptor(_claims)


def _claims(args):
    if args.get("blockName") not in HingedDoors.BLOCKS:
        return False
    if not isShifting():
        return True
    held = clientApi.GetEngineCompFactory().CreateItem(clientApi.GetLocalPlayerId()).GetCarriedItem()
    return not held or held.get("count", 0) <= 0
