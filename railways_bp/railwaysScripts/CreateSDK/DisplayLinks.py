# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.DisplayLink.DisplaySource')
_b1 = ModuleBinding('Content.Shared.DisplayLink.DisplayTarget')

SingleLineDisplaySource = _b0.bind('SingleLineDisplaySource')
DisplayTarget = _b1.bind('DisplayTarget')
DisplayTargetStats = _b1.bind('DisplayTargetStats')
