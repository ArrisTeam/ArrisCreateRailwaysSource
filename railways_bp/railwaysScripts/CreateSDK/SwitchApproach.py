# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Train.ManualControl')
_b1 = ModuleBinding('Content.Shared.TrainGraph.EdgeData')
_b2 = ModuleBinding('Content.Shared.Train.TravellingPoint')

CONTROL_HOOKS = _b0.bind('CONTROL_HOOKS')
setSkipSwitches = _b1.bind('setSkipSwitches')
STEER_LEFT = _b2.bind('STEER_LEFT')
STEER_RIGHT = _b2.bind('STEER_RIGHT')
