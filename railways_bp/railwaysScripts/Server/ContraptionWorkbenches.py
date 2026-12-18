# -*- coding: utf-8 -*-

from ..CreateSDK.ContraptionWorkbenches import VANILLA_SCREENS, register
from ..QuModLibs.Server import serverApi
from ..Shared import ContraptionWorkbenches

compFactory = serverApi.GetEngineCompFactory()


def registerContraptionWorkbenches(ctx):
    if not VANILLA_SCREENS:
        register(list(ContraptionWorkbenches.WORKBENCH_BLOCKS), openWorkbench)
        return
    from . import ContraptionScreens

    register(list(ContraptionWorkbenches.SCREEN_BLOCKS), ContraptionScreens.openScreen)


def openWorkbench(event):
    comp = compFactory.CreateBlockInfo(event.playerId)
    return bool(comp and comp.OpenWorkBench())
