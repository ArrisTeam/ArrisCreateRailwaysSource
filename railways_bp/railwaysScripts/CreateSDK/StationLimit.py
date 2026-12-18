# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Train.StationRules')

addToggle = _b0.bind('addToggle')
addOccupantRule = _b0.bind('addOccupantRule')
