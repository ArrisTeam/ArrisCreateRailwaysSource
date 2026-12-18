# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Contraption.PaletteBlockEntityPose')
_b1 = ModuleBinding('Content.Server.Helpers.MountedVisualData')

registerExternalRule = _b0.bind('registerExternalRule')
register = _b1.bind('register')
