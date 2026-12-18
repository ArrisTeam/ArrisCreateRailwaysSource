# -*- coding: utf-8 -*-

FUEL_INTERFACE = "railways:portable_fuel_interface"
ACTOR = "railways:contraption_portable_fuel_interface"
MAIN_INTERFACE = "create:portable_fluid_interface"


def registerBlock(ext):
    from ..CreateSDK.PortableFuelInterface import BLOCK_BEHAVIOURS, BLOCK_COMPONENTS
    ext.registerBlock(FUEL_INTERFACE, components=list(BLOCK_COMPONENTS[MAIN_INTERFACE]),
                      behaviours=list(BLOCK_BEHAVIOURS.get(MAIN_INTERFACE, [])))
    result = ext.portableInterfaces.register(FUEL_INTERFACE, ACTOR)
    if not result.get("ok"):
        raise RuntimeError("portableInterfaces.register failed: %s" % result.get("error"))
