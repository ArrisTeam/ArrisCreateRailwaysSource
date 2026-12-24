# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Copycat')

getCopycatManager = _b0.bind('getCopycatManager')
statesChanged = _b0.bind('statesChanged')
setShapeSneakWrench = _b0.bind('setShapeSneakWrench')
