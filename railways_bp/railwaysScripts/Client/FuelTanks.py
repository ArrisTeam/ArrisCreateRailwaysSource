# -*- coding: utf-8 -*-

from ..CreateSDK.FuelTanks import addFluidTank
from ..Shared import FuelTanks


def registerFuelTanksClient(ctx):
    FuelTanks.registerBlocks(ctx.ext)
    addFluidTank(FuelTanks.FUEL_TANK, boiler=False, acceptsFluid=FuelTanks.acceptsFluid)
