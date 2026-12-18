# -*- coding: utf-8 -*-

from ..CreateSDK.RollerTrackReplace import (_curveTrackCost, blockOf, curvesAt, enableExtraMode, getPiecesAt, isTrackBlock,
                                            isTrackItem, materialOfCurve, ofItem, replaceMaterial, setCurveMaterial,
                                            setExtraModePaver)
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
    swap = RollerTrackReplace.needsBlockSwap(block["name"], getPiecesAt(dimensionId, trackPos), blockOf(material), material)
    if swap and context.extract(1):
        replaceMaterial(dimensionId, trackPos, material)
    for key, record in curvesAt(dimensionId, trackPos):
        if materialOfCurve(record) != material and context.extract(_curveTrackCost(record)):
            setCurveMaterial(dimensionId, key, material)
