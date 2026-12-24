# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Helpers.SlidingDoorWorld')

writeStates = _b0.bind('writeStates')
wrenchTargetPos = _b0.bind('wrenchTargetPos')
setDoorMode = _b0.bind('setDoorMode')
storedModeAt = _b0.bind('storedModeAt')
