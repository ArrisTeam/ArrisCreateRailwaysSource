# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Behaviours.WrenchableBehaviour')
_b1 = ModuleBinding('Content.Shared.Behaviours.IWrenchable')

WrenchableBehaviour = _b0.bind('WrenchableBehaviour')
WrenchResult = _b1.bind('WrenchResult')
