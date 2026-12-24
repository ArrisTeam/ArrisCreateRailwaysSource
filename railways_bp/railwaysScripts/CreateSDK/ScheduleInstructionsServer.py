# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Train.ScheduleRuntime')

COMPLETED_HOOKS = _b0.bind('COMPLETED_HOOKS')
