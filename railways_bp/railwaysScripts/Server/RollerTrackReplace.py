# -*- coding: utf-8 -*-

from ..CreateSDK.RollerTrackReplace import (_curveTrackCost, blockOf, curvesAt, enableExtraMode, getPiecesAt, isTrackBlock,
                                            isTrackItem, itemOf, materialOfCurve, ofItem, replaceMaterial,
                                            setCurveMaterial, setExtraModePaver)
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import RollerTrackReplace

compFactory = serverApi.GetEngineCompFactory()


def registerRollerTrackReplace(ctx):
    enableExtraMode(RollerTrackReplace.NAME, RollerTrackReplace.ICON, isTrackItem)
    setExtraModePaver(pave)


def pave(context):
    material = ofItem(context.filterItem)
    if material is None:
        return
    dimensionId = context.dimensionId
    trackPos = RollerTrackReplace.trackPosition(context.pos, context.profile)
    block = compFactory.CreateBlockInfo(levelId).GetBlockNew(trackPos, dimensionId) or {}
    if not isTrackBlock(block.get("name", "")):
        return
    pieces = getPiecesAt(dimensionId, trackPos)
    if RollerTrackReplace.needsBlockSwap(block["name"], pieces, blockOf(material), material) and context.extract(1) \
            and replaceMaterial(dimensionId, trackPos, material):
        itemComp = compFactory.CreateItem(levelId)
        for piece in pieces or ():
            itemComp.SpawnItemToLevel({"newItemName": itemOf(piece), "newAuxValue": 0, "count": 1}, dimensionId,
                                      tuple(v + 0.5 for v in trackPos))
    for key, record in curvesAt(dimensionId, trackPos):
        if materialOfCurve(record) != material and context.extract(_curveTrackCost(record)):
            setCurveMaterial(dimensionId, key, material)
