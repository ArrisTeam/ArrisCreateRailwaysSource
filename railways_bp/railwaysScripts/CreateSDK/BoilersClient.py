# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.BlockStateDecoder')
_b1 = ModuleBinding('Content.Shared.BuildPermission')
_b2 = ModuleBinding('Content.Shared.Base.PlacementAssist')
_b3 = ModuleBinding('Content.Shared.ExtendoGrip')
_b4 = ModuleBinding('Content.Shared.Base.Replaceable')
_b5 = ModuleBinding('Content.Client.CarriedItemCache')
_b6 = ModuleBinding('Content.Client.AimInput')
_b7 = ModuleBinding('Content.Client.InteractionHandlers.ClientInteractionManager')

getBlockStatesFromAux = _b0.bind('getBlockStatesFromAux')
mayBuild = _b1.bind('mayBuild')
assistRange = _b2.bind('assistRange')
holdsSingle = _b3.bind('holdsSingle')
isReplaceableName = _b4.bind('isReplaceableName')
offhandItemName = _b5.bind('offhandItemName')
clickPick = _b6.bind('clickPick')
registerItemUseOnInterceptor = _b7.bind('registerItemUseOnInterceptor')
