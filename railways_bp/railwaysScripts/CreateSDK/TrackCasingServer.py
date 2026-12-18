# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Train.TrackStore')
_b1 = ModuleBinding('Content.Server.Helpers.ContraptionRollerActor')

getCasing = _b0.bind('getCasing')
setCasing = _b0.bind('setCasing')
getCurveCasing = _b0.bind('getCurveCasing')
setCurveCasing = _b0.bind('setCurveCasing')
getShapeAt = _b0.bind('getShapeAt')
getMaterialAt = _b0.bind('getMaterialAt')
curvesAt = _b0.bind('curvesAt')
getCurveByKey = _b0.bind('getCurveByKey')
onCasingChangedHooks = _b0.bind('onCasingChangedHooks')
setTrackVisitHook = _b1.bind('setTrackVisitHook')
