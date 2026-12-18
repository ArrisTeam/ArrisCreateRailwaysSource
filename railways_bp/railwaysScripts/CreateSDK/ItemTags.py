# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Config.CreateTags')

getCustomTags = _b0.bind('getCustomTags')
