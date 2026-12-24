# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Contraption.MechanicalRoller')
_b1 = ModuleBinding('Content.Server.Helpers.ContraptionRollerActor')
_b2 = ModuleBinding('Content.Server.Train.TrackStore')
_b3 = ModuleBinding('Content.Shared.TrackMaterials')

enableExtraMode = _b0.bind('enableExtraMode')
setExtraModePaver = _b1.bind('setExtraModePaver')
replaceMaterial = _b2.bind('replaceMaterial')
setCurveMaterial = _b2.bind('setCurveMaterial')
getPiecesAt = _b2.bind('getPiecesAt')
curvesAt = _b2.bind('curvesAt')
materialOfCurve = _b2.bind('materialOfCurve')
_curveTrackCost = _b2.bind('_curveTrackCost')
isTrackBlock = _b3.bind('isTrackBlock')
isTrackItem = _b3.bind('isTrackItem')
ofItem = _b3.bind('ofItem')
blockOf = _b3.bind('blockOf')
itemOf = _b3.bind('itemOf')
