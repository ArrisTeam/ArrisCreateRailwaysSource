# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.PlacementHelpers.PlacementHelperRegistry')
_b1 = ModuleBinding('Content.Server.PlacementHelpers.IPlacementHelper')
_b2 = ModuleBinding('Content.Server.PlacementHelpers.PlacementOffset')
_b3 = ModuleBinding('Content.Shared.Base.PlacementAssist')
_b4 = ModuleBinding('Content.Server.Helpers.ExtendoGrips')

getRegistry = _b0.bind('getRegistry')
IPlacementHelper = _b1.bind('IPlacementHelper')
PlacementOffset = _b2.bind('PlacementOffset')
assistRange = _b3.bind('assistRange')
holdsSingle = _b4.bind('holdsSingle')
