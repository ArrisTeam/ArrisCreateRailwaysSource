# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Redstone.ChunkWarmup')

pending = _b0.bind('pending')
later = _b0.bind('later')
