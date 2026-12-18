# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Base.Replaceable')

VANILLA_REPLACEABLE_BLOCKS = _b0.bind('VANILLA_REPLACEABLE_BLOCKS')
isReplaceableName = _b0.bind('isReplaceableName')
