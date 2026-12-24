# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Helpers.LadderSupport')
_b1 = ModuleBinding('Content.Server.Systems.Ladders')

survives = _b0.bind('survives')
turnLadder = _b1.bind('turnLadder')
