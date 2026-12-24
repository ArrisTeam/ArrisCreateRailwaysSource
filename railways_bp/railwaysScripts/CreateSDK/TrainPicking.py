# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Train.CarriageEntities')
_b1 = ModuleBinding('Content.Shared.Train.CarriageFrame')

poseOf = _b0.bind('poseOf')
initialYawOf = _b0.bind('initialYawOf')
rayHitsBlock = _b1.bind('rayHitsBlock')
lookDirection = _b1.bind('lookDirection')
forwardFromYawPitch = _b1.bind('forwardFromYawPitch')
