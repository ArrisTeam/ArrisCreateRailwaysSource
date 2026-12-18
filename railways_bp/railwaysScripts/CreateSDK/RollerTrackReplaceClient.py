# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Contraption.MechanicalRoller')
_b1 = ModuleBinding('Content.Shared.TrackMaterials')

enableExtraMode = _b0.bind('enableExtraMode')
isTrackItem = _b1.bind('isTrackItem')
