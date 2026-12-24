# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Client.UiManager.uiScripts.UiCursorPos')
_b1 = ModuleBinding('Content.Client.Interactions.ToolboxBeltInteraction')

getInputMode = _b0.bind('getInputMode')
getPointerPos = _b0.bind('getPointerPos')
links = _b1.bind('links')
claimsKey = _b1.bind('claimsKey')
