# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Contraption.PaletteBlockEntityPose')
_b1 = ModuleBinding('Content.Client.Contraption.ActorVisuals')
_b2 = ModuleBinding('Content.Client.Contraption.RenderState')
_b3 = ModuleBinding('Content.Shared.Contraption.PaletteLooks')

registerExternalRule = _b0.bind('registerExternalRule')
register = _b1.bind('register')
_renderState = _b2.bind('_renderState')
Cell = _b3.bind('Cell')
Pose = _b3.bind('Pose')
WHOLE_SHAFT = _b3.bind('WHOLE_SHAFT')
