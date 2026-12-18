# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.SuperGlueItems')
_b1 = ModuleBinding('Content.Client.Interactions.SuperGlueInteraction')

isGlueItem = _b0.bind('isGlueItem')
_aimedBlock = _b1.bind('_aimedBlock')
_createClusterSfx = _b1.bind('_createClusterSfx')
_destroySfxList = _b1.bind('_destroySfxList')
