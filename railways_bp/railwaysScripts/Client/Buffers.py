# -*- coding: utf-8 -*-

from ..CreateSDK.ClientInteractions import isShifting, registerBlockUseInterceptor
from ..CreateSDK.Copycats import addShape
from ..QuModLibs.Client import clientApi
from ..Shared import Buffers


def registerBuffersClient(ctx):
    for base in Buffers.COPYCAT_HEADSTOCKS:
        addShape(base, states=Buffers.COPYCAT_SHAPE_STATES)
    registerBlockUseInterceptor(_claims)


def _claims(args):
    blockName = args.get("blockName")
    if blockName not in Buffers.ALL or isShifting():
        return False
    held = clientApi.GetEngineCompFactory().CreateItem(clientApi.GetLocalPlayerId()).GetCarriedItem()
    if not held or held.get("count", 0) <= 0:
        return False
    return Buffers.claimsUse(blockName, held.get("newItemName") or "")
