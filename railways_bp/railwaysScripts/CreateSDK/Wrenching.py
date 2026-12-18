# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Interactions.WrenchInteraction')
_b1 = ModuleBinding('Content.Shared.BuildPermission')

_playWrenchRotateSound = _b0.bind('_playWrenchRotateSound')
_playWrenchRemoveSound = _b0.bind('_playWrenchRemoveSound')
mayBuild = _b1.bind('mayBuild')
