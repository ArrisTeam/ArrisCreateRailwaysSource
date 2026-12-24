# -*- coding: utf-8 -*-

from ..CreateSDK.CopycatServer import getCopycatManager
from ..Shared import Palettes

_ext = [None]


def bindHost(ctx):
    if ctx.hasCapability("block_entity_write_touch"):
        _ext[0] = ctx.ext


def isCopycat(blockName):
    return getCopycatManager().isCopycatBlock(blockName)


def copycatMaterial(pos, dimensionId, blockName):
    manager = getCopycatManager()
    if not manager.isCopycatBlock(blockName):
        return None
    material = manager.materialAt(dimensionId, pos)
    return material if material and material.get("blockName") in Palettes.BLOCKS else None


def repaintCopycat(pos, dimensionId, material, newName):
    if not getCopycatManager().replaceMaterialAt(dimensionId, pos, newName, material["blockAux"], material.get("axis")):
        return False
    if _ext[0] is not None:
        _ext[0].afterBlockEntityWrite(pos, dimensionId)
    return True
