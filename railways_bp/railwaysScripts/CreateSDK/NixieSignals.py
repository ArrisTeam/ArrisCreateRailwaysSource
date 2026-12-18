# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Server.DisplayLink.Targets.Nixie')
_b1 = ModuleBinding('Content.Server.DisplayLink.Sources.Nixie')
_b2 = ModuleBinding('Content.Shared.DisplayLink.NixieRules')

addSignalSource = _b0.bind('addSignalSource')
OVERRIDE_LINES = _b1.bind('OVERRIDE_LINES')
NO_LABEL_TARGETS = _b1.bind('NO_LABEL_TARGETS')
fullText = _b2.bind('fullText')
