# -*- coding: utf-8 -*-

from ..CreateSDK.CopycatServer import getCopycatManager
from ..Shared import Palettes


def isCopycat(blockName):
    return getCopycatManager().isCopycatBlock(blockName)


def copycatMaterial(pos, dimensionId, blockName):
    manager = getCopycatManager()
    if not manager.isCopycatBlock(blockName):
        return None
    material = manager.materialAt(dimensionId, pos)
    return material if material and material.get("blockName") in Palettes.BLOCKS else None


def repaintCopycat(pos, dimensionId, material, newName):
    return bool(getCopycatManager().replaceMaterialAt(dimensionId, pos, newName, material["blockAux"],
                                                      material.get("axis")))
