# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Client.Systems.TrackTargetOverlaySystem')
_b1 = ModuleBinding('Content.Shared.TrackShapes')

_poseStraight = _b0.bind('_poseStraight')
SHAPE_TO_STATE = _b1.bind('SHAPE_TO_STATE')
BASE_ORDER = _b1.bind('BASE_ORDER')
