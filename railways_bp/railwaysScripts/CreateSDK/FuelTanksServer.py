# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Placements.FluidTankPlacement')

FluidTankPlacement = _b0.bind('FluidTankPlacement')
