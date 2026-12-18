# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Contraption.CollisionShape')

classify = _b0.bind('classify')
FULL = _b0.bind('FULL')
