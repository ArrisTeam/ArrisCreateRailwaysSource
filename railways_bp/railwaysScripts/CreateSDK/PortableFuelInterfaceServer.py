# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Helpers.PortableFluidInterfaceBridge')
_b1 = ModuleBinding('Content.Server.Placements.SneakInvertPlacement')

addFluidInterface = _b0.bind('addFluidInterface')
_SneakInvertOnlyPlacement = _b1.bind('_SneakInvertOnlyPlacement')
