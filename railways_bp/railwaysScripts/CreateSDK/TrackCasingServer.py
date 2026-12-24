# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Train.TrackStore')
_b1 = ModuleBinding('Content.Server.Helpers.ContraptionRollerActor')
_b2 = ModuleBinding('Content.Server.Helpers.BlockFaces')

getCasing = _b0.bind('getCasing')
setCasing = _b0.bind('setCasing')
getCurveCasing = _b0.bind('getCurveCasing')
setCurveCasing = _b0.bind('setCurveCasing')
getShapeAt = _b0.bind('getShapeAt')
getMaterialAt = _b0.bind('getMaterialAt')
curvesAt = _b0.bind('curvesAt')
getCurveByKey = _b0.bind('getCurveByKey')
onCasingChangedHooks = _b0.bind('onCasingChangedHooks')
tracksIn = _b0.bind('tracksIn')
getPiecesAt = _b0.bind('getPiecesAt')
onTrackPlacedHooks = _b0.bind('onTrackPlacedHooks')
_load = _b0.bind('_load')
setTrackVisitHook = _b1.bind('setTrackVisitHook')
isFaceSturdy = _b2.bind('isFaceSturdy')
