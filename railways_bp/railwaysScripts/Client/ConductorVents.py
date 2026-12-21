# -*- coding: utf-8 -*-

from ..CreateSDK.Copycats import addShape
from ..Shared import ConductorVents


def registerConductorVentsClient(ctx):
    addShape(ConductorVents.VENT, states=ConductorVents.SHAPE_STATES)
