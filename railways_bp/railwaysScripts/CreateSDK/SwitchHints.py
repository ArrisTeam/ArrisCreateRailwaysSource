# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Helpers.RpcGuard')
_b1 = ModuleBinding('Content.Server.Train.RailwayManager')

MODE_ANY = _b0.bind('MODE_ANY')
rpcEndpoint = _b0.bind('rpcEndpoint')
MANAGER = _b1.bind('MANAGER')
