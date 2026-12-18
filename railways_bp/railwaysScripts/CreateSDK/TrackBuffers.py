# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.TrainGraph.EdgePoints')
_b1 = ModuleBinding('Content.Shared.Train.TrainObstacles')
_b2 = ModuleBinding('Content.Shared.TrackMaterials')
_b3 = ModuleBinding('Content.Server.Train.TrackStore')
_b4 = ModuleBinding('Content.Server.Train.TrackConnect')
_b5 = ModuleBinding('Content.Server.Train.TrackItemHandler')
_b6 = ModuleBinding('Content.Server.Train.TrackGraphHelper')
_b7 = ModuleBinding('Content.Server.Train.TrackTargetingHandler')
_b8 = ModuleBinding('Content.Server.Helpers.SoundHelper')
_b9 = ModuleBinding('Content.Server.Train.RailwayManager')

SingleBlockEntityEdgePoint = _b0.bind('SingleBlockEntityEdgePoint')
EdgePointType = _b0.bind('EdgePointType')
addObstacleType = _b1.bind('addObstacleType')
trackTypeOf = _b2.bind('trackTypeOf')
getShapeAt = _b3.bind('getShapeAt')
getMaterialAt = _b3.bind('getMaterialAt')
getNearestTrackAxis = _b4.bind('getNearestTrackAxis')
_lookVec = _b5.bind('_lookVec')
withGraphLocation = _b6.bind('withGraphLocation')
MESSAGES = _b7.bind('MESSAGES')
_tip = _b7.bind('_tip')
playDenySound = _b8.bind('playDenySound')
MANAGER = _b9.bind('MANAGER')
