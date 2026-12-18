# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.SlidingDoors')

addDoor = _b0.bind('addDoor')
enableDoorModes = _b0.bind('enableDoorModes')
facingFromCardinal = _b0.bind('facingFromCardinal')
placementSides = _b0.bind('placementSides')
doorLocalClick = _b0.bind('doorLocalClick')
hingeForPlacement = _b0.bind('hingeForPlacement')
