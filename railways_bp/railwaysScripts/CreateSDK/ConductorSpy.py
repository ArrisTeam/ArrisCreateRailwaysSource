# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Helpers.RpcGuard')

rpcEndpoint = _b0.bind('rpcEndpoint')
MODE_ANY = _b0.bind('MODE_ANY')
MODE_USE = _b0.bind('MODE_USE')
RATE_STREAM = _b0.bind('RATE_STREAM')
