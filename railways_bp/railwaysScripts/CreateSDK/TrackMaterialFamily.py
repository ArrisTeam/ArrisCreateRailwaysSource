# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.TrackMaterials')

addMaterial = _b0.bind('addMaterial')
addTrackType = _b0.bind('addTrackType')
isTrackBlock = _b0.bind('isTrackBlock')
textureIndexOf = _b0.bind('textureIndexOf')
signalLiftOf = _b0.bind('signalLiftOf')
isGirdable = _b0.bind('isGirdable')
