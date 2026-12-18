# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Placements.Server')
_b1 = ModuleBinding('Content.Server.SneakInput')
_b2 = ModuleBinding('Content.Server.Placements.RotatedPillarKinetic')

PlacementRules = _b0.bind('PlacementRules')
isShifting = _b1.bind('isShifting')
RotatedPillarKineticPlacement = _b2.bind('RotatedPillarKineticPlacement')
