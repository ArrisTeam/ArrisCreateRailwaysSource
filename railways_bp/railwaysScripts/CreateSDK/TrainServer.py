# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Train.BogeySelection')
_b1 = ModuleBinding('Content.Server.Helpers.RpcGuard')

select = _b0.bind('select')
rpcEndpoint = _b1.bind('rpcEndpoint')
MODE_USE = _b1.bind('MODE_USE')
oneOf = _b1.bind('oneOf')
