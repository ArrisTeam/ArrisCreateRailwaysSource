# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.TrainSchedule')

registerInstructionType = _b0.bind('registerInstructionType')
limitWildcards = _b0.bind('limitWildcards')
_cleanItem = _b0.bind('_cleanItem')
_itemLabel = _b0.bind('_itemLabel')
_text = _b0.bind('_text')
