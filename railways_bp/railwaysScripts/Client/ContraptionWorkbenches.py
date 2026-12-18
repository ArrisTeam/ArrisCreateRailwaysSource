# -*- coding: utf-8 -*-

from ..CreateSDK.ContraptionWorkbenchesClient import VANILLA_SCREENS, register
from ..Shared import ContraptionWorkbenches


def registerContraptionWorkbenchesClient(ctx):
    register(list(ContraptionWorkbenches.blocksFor(VANILLA_SCREENS)))
