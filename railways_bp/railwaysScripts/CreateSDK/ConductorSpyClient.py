# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Client.UseKeyInput')

UseKeyEdge = _b0.bind('UseKeyEdge')
onPress = _b0.bind('onPress')
onHold = _b0.bind('onHold')
onTapRelease = _b0.bind('onTapRelease')
