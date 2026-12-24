# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Client.Train.CarriageSounds')
_b1 = ModuleBinding('Content.Client.Train.CarriageParticles')

addStyleSounds = _b0.bind('addStyleSounds')
loopVolumeOf = _b0.bind('loopVolumeOf')
addStyleParticles = _b1.bind('addStyleParticles')
