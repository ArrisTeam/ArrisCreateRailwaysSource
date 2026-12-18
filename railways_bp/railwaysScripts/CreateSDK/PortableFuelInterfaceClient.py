# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Client.Placements.SixFaceMechanica')

PortableStorageInterfacePlacement = _b0.bind('PortableStorageInterfacePlacement')
