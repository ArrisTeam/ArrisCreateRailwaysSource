# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Toolboxes')
_b1 = ModuleBinding('Content.Client.LogisticsSounds')

Lid = _b0.bind('Lid')
lidSound = _b0.bind('lidSound')
toolboxOpen = _b1.bind('toolboxOpen')
toolboxLidClosing = _b1.bind('toolboxLidClosing')
toolboxLatched = _b1.bind('toolboxLatched')
