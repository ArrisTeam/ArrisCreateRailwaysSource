# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Train.StationAssembly')

isAssembling = _b0.bind('isAssembling')
tryEnterAssemblyMode = _b0.bind('tryEnterAssemblyMode')
assemble = _b0.bind('assemble')
tryDisassembleTrain = _b0.bind('tryDisassembleTrain')
components = _b0.bind('components')
edgePoint = _b0.bind('edgePoint')
enterAssemblyMode = _b0.bind('enterAssemblyMode')
exitAssemblyMode = _b0.bind('exitAssemblyMode')
