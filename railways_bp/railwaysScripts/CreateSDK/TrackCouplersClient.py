# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Client.Systems.TrackTargetOverlaySystem')
_b1 = ModuleBinding('Content.Shared.TrackShapes')
_b2 = ModuleBinding('Content.Client.Systems.TrackOutlineSystem')
_b3 = ModuleBinding('Content.Client.Train.TrackRenderClient')

_poseStraight = _b0.bind('_poseStraight')
SHAPE_TO_STATE = _b1.bind('SHAPE_TO_STATE')
BASE_ORDER = _b1.bind('BASE_ORDER')
AXES = _b1.bind('AXES')
getNormal = _b1.bind('getNormal')
decodeShape = _b1.bind('decodeShape')
STATE_BASE = _b1.bind('STATE_BASE')
STATE_ROT = _b1.bind('STATE_ROT')
_targetSession = _b2.bind('_targetSession')
_hoverState = _b2.bind('_hoverState')
cellEntry = _b3.bind('cellEntry')
casingOf = _b3.bind('casingOf')
curveRecord = _b3.bind('curveRecord')
