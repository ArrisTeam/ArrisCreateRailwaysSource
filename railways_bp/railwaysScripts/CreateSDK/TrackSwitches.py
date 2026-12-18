# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.TrainGraph.EdgePoints')
_b1 = ModuleBinding('Content.Shared.TrackTargeting')
_b2 = ModuleBinding('Content.Shared.TrainGraph.SignalPropagator')
_b3 = ModuleBinding('Content.Shared.TrainGraph.TrackNodeLocation')
_b4 = ModuleBinding('Content.Server.Placements.TrackTargetPlacement')
_b5 = ModuleBinding('Content.Server.Train.TrackGraphHelper')
_b6 = ModuleBinding('Content.Server.Train.RailwayManager')

SingleBlockEntityEdgePoint = _b0.bind('SingleBlockEntityEdgePoint')
EdgePointType = _b0.bind('EdgePointType')
addCoexistingType = _b0.bind('addCoexistingType')
addStraightOnlyType = _b1.bind('addStraightOnlyType')
notifyTrains = _b2.bind('notifyTrains')
TrackNodeLocation = _b3.bind('TrackNodeLocation')
_TrackTargetPlacement = _b4.bind('_TrackTargetPlacement')
locate = _b5.bind('locate')
globalTargetPos = _b5.bind('globalTargetPos')
bezierOf = _b5.bind('bezierOf')
MANAGER = _b6.bind('MANAGER')
