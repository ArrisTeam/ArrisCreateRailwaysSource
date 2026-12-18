# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.BogeyStyles')

addBogeyBlock = _b0.bind('addBogeyBlock')
addStyle = _b0.bind('addStyle')
addGaugeMapping = _b0.bind('addGaugeMapping')
addStandardMapping = _b0.bind('addStandardMapping')
