# -*- coding: utf-8 -*-

from ..CreateSDK.ContraptionScreens import currentCenter, openVanillaScreen
from ..QuModLibs.Server import serverApi
from ..Shared import ContraptionWorkbenches

compFactory = serverApi.GetEngineCompFactory()


def openScreen(event):
    return bool(openVanillaScreen(event.playerId, event.blockName, followCell(event)))


def followCell(event):
    last = [event.center]

    def stillValid():
        center = currentCenter(event.contraptionId, event.relPos)
        if center is not None:
            last[0] = center
        if compFactory.CreateDimension(event.playerId).GetEntityDimensionId() != event.dimensionId:
            return False
        foot = compFactory.CreatePos(event.playerId).GetFootPos()
        return bool(foot) and ContraptionWorkbenches.withinReach(foot, last[0])

    return stillValid
