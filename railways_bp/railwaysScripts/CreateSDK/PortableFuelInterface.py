# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.Config.Blocks.ProcessingBlocks')

BLOCK_COMPONENTS = _b0.bind('BLOCK_COMPONENTS')
BLOCK_BEHAVIOURS = _b0.bind('BLOCK_BEHAVIOURS')
