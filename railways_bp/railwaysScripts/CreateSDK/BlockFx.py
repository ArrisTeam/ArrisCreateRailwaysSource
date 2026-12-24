# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.Helpers.SoundHelper')

playBlockDestroyEffect = _b0.bind('playBlockDestroyEffect')
playBlockPlaceSound = _b0.bind('playBlockPlaceSound')
playValueSettingsFeedbackSound = _b0.bind('playValueSettingsFeedbackSound')
