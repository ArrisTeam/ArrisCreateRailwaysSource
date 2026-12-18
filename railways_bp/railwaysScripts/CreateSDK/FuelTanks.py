# -*- coding: utf-8 -*-
from ._binding import ModuleBinding, requireHost

requireHost(__name__)

_b0 = ModuleBinding('Content.Shared.BlockFamilies')
_b1 = ModuleBinding('Content.Shared.Config.Blocks.LogisticsBlocks')
_b2 = ModuleBinding('Content.Shared.Train.TrainFuelSources')
_b3 = ModuleBinding('Content.Shared.Fluids.FluidContainerRegistry')
_b4 = ModuleBinding('Content.Shared.FurnaceFuels')

addFluidTank = _b0.bind('addFluidTank')
BLOCK_COMPONENTS = _b1.bind('BLOCK_COMPONENTS')
BLOCK_BEHAVIOURS = _b1.bind('BLOCK_BEHAVIOURS')
addCarriageFuelSource = _b2.bind('addCarriageFuelSource')
FluidContainerRegistry = _b3.bind('FluidContainerRegistry')
burnTicksFor = _b4.bind('burnTicksFor')
