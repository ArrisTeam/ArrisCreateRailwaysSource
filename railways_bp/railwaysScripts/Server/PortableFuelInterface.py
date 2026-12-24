# -*- coding: utf-8 -*-

from ..CreateSDK.PortableFuelInterfaceServer import _SneakInvertOnlyPlacement, addFluidInterface
from ..Shared import FuelTanks, PortableFuelInterface


def registerPortableFuelInterface(ctx):
    PortableFuelInterface.registerBlock(ctx.ext)
    addFluidInterface(PortableFuelInterface.FUEL_INTERFACE, [FuelTanks.FUEL_TANK])
    if ctx.hasCapability("redstone_signals"):
        ctx.ext.redstone.registerConsumerBlock(PortableFuelInterface.FUEL_INTERFACE)
    type("RailwaysPortableFuelInterfacePlacement", (_SneakInvertOnlyPlacement,),
         {"BLOCK_ID": PortableFuelInterface.FUEL_INTERFACE})
