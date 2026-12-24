# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.InteractionHandlers.ServerInteractionManager')

_registerHandler = _b0.bind('_registerHandler')
checkCooldown = _b0.bind('checkCooldown')
swingPlayerHand = _b0.bind('swingPlayerHand')
CONSUMED_NO_SWING = _b0.bind('CONSUMED_NO_SWING')
