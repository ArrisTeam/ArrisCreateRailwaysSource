# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Train.TrackStore')
_b1 = ModuleBinding('Content.Shared.TrackMaterials')

getPiecesAt = _b0.bind('getPiecesAt')
isTrackBlock = _b1.bind('isTrackBlock')
ofBlock = _b1.bind('ofBlock')
itemOf = _b1.bind('itemOf')
