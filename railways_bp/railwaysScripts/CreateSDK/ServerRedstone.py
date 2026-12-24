# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Redstone.RedstoneIO')
_b1 = ModuleBinding('Content.Server.EventRegistry')
_b2 = ModuleBinding('Content.Server.Redstone.ReceivedSignal')

circuitInput = _b0.bind('circuitInput')
turnedOffBeside = _b0.bind('turnedOffBeside')
registerHandler = _b1.bind('registerHandler')
throughReceiver = _b2.bind('throughReceiver')
