# -*- coding: utf-8 -*-

from ..CreateSDK.PortableFuelInterfaceServer import _SneakInvertOnlyPlacement, addFluidInterface
from ..Shared import FuelTanks, PortableFuelInterface


def registerPortableFuelInterface(ctx):
    PortableFuelInterface.registerBlock(ctx.ext)
    addFluidInterface(PortableFuelInterface.FUEL_INTERFACE, [FuelTanks.FUEL_TANK])
    type("RailwaysPortableFuelInterfacePlacement", (_SneakInvertOnlyPlacement,),
         {"BLOCK_ID": PortableFuelInterface.FUEL_INTERFACE})
