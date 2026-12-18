# -*- coding: utf-8 -*-

from ..CreateSDK.FuelTanks import addCarriageFuelSource, addFluidTank
from ..CreateSDK.FuelTanksServer import FluidTankPlacement
from ..Shared import FuelTanks
from .Configs import option


def registerFuelTanks(ctx):
    FuelTanks.registerBlocks(ctx.ext)
    FuelTanks.setRealisticProvider(lambda: option("realisticFuelTanks"))
    addFluidTank(FuelTanks.FUEL_TANK, boiler=False, acceptsFluid=FuelTanks.acceptsFluid)
    type("RailwaysFuelTankPlacement", (FluidTankPlacement,), {"BLOCK_ID": FuelTanks.FUEL_TANK})
    addCarriageFuelSource(fuelFromCarriage)


def fuelFromCarriage(carriage):
    storage = carriage.storage
    if storage is None:
        return 0
    tanks = [entry["fluidTank"] for entry in storage.containers
             if isinstance(entry, dict) and isinstance(entry.get("fluidTank"), dict)
             and storage.nameOf(entry) == FuelTanks.FUEL_TANK]
    ticks = FuelTanks.drainForFuel(tanks, FuelTanks.bucketBurnTicks) if tanks else 0
    if ticks > 0:
        storage.changeDetected()
    return ticks
