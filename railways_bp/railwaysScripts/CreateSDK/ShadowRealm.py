# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Train.Train')
_b1 = ModuleBinding('Content.Shared.Train.TrainRelocation')
_b2 = ModuleBinding('Content.Server.Train.TrainRelocationServer')
_b3 = ModuleBinding('Content.Server.Train.RailwayManager')
_b4 = ModuleBinding('Content.Server.Train.TrackStore')
_b5 = ModuleBinding('Content.Server.Train.TrackTargetingHandler')
_b6 = ModuleBinding('Content.Server.SneakInput')

Train = _b0.bind('Train')
apply = _b1.bind('apply')
_probeAt = _b2.bind('_probeAt')
MANAGER = _b3.bind('MANAGER')
getShapeAt = _b4.bind('getShapeAt')
_tip = _b5.bind('_tip')
isShifting = _b6.bind('isShifting')
