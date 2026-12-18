# -*- coding: utf-8 -*-

from ..CreateSDK.PortableFuelInterfaceClient import PortableStorageInterfacePlacement
from ..Shared import PortableFuelInterface


def registerPortableFuelInterfaceClient(ctx):
    PortableFuelInterface.registerBlock(ctx.ext)
    type("RailwaysPortableFuelInterfaceClientPlacement", (PortableStorageInterfacePlacement,),
         {"BLOCK_ID": PortableFuelInterface.FUEL_INTERFACE})
