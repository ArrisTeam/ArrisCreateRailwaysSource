# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Client.InteractionHandlers.ClientInteractionManager')
_b1 = ModuleBinding('Content.Client.SneakInput')
_b2 = ModuleBinding('Content.Client.CarriedItemCache')

registerBlockUseInterceptor = _b0.bind('registerBlockUseInterceptor')
registerItemUseOnInterceptor = _b0.bind('registerItemUseOnInterceptor')
isShifting = _b1.bind('isShifting')
holdsItem = _b2.bind('holdsItem')
