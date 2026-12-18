# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.TrackMaterials')

isTrackBlock = _b0.bind('isTrackBlock')
trackTypeOf = _b0.bind('trackTypeOf')
ANDESITE = _b0.bind('ANDESITE')
