# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Train.TrainRelocationServer')
_b1 = ModuleBinding('Content.Shared.Train.TrainSplitting')
_b2 = ModuleBinding('Content.Server.Train.RailwayManager')

sessionTrainId = _b0.bind('sessionTrainId')
UNLIMITED_RANGE_RULES = _b0.bind('UNLIMITED_RANGE_RULES')
_sessions = _b0.bind('_sessions')
tryToParkNearby = _b1.bind('tryToParkNearby')
MANAGER = _b2.bind('MANAGER')
