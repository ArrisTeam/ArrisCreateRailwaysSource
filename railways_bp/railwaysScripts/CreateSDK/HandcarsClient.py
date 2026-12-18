# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Client.Train.CarriageSounds')

addStyleSounds = _b0.bind('addStyleSounds')
