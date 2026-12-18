# -*- coding: utf-8 -*-

FUEL_TANK = "railways:fuel_tank"
PORTABLE_FUEL_INTERFACE = "railways:portable_fuel_interface"
MAIN_TANK = "create:fluid_tank"
DRAIN = 100
EMPTY_BUCKET = "minecraft:bucket"

_fuelTypes = {}
_realistic = [lambda: True]
try:
    _STRING_TYPES = (basestring,)
except NameError:
    _STRING_TYPES = (str,)


def addFuelType(fluids, fuelTicks=400, invalid=False):
    names = (fluids,) if isinstance(fluids, _STRING_TYPES) else tuple(fluids)
    for name in names:
        _fuelTypes[str(name)] = (int(fuelTicks), bool(invalid))


def burnTicksOf(fluidName, bucketBurnTicks):
    kind = _fuelTypes.get(fluidName)
    if kind is not None:
        return 0 if kind[1] else kind[0]
    return int(bucketBurnTicks(fluidName) or 0) // 10 // 4


def isFuel(fluidName, bucketBurnTicks):
    return fluidName in _fuelTypes or int(bucketBurnTicks(fluidName) or 0) > 0


def isFuelForTanks(fluidName, realisticFuelTanks, bucketBurnTicks):
    return not realisticFuelTanks or isFuel(fluidName, bucketBurnTicks)


def setRealisticProvider(provider):
    _realistic[0] = provider


def bucketBurnTicks(fluidName):
    from ..CreateSDK.FuelTanks import FluidContainerRegistry, burnTicksFor
    rule = FluidContainerRegistry.findFillingRule(EMPTY_BUCKET, fluidName)
    return burnTicksFor(rule.result) if rule is not None else 0


def acceptsFluid(fluidName):
    return isFuelForTanks(fluidName, bool(_realistic[0]()), bucketBurnTicks)


def drainPlan(tanks, amount=DRAIN):
    remaining = int(amount)
    fluid, got, plan = None, 0, []
    for tank in tanks:
        held = int(tank.get("fluidAmount", 0) or 0) if tank.get("fluidName") else 0
        take = min(remaining, held)
        if take <= 0:
            continue
        remaining -= take
        plan.append((tank, take))
        identity = (tank.get("fluidName"), int(tank.get("fluidAux", 0) or 0), tank.get("fluidNbt") or None)
        if fluid is None:
            fluid, got = identity, take
        elif identity == fluid:
            got += take
        if remaining <= 0:
            break
    return fluid, got, plan


def drainForFuel(tanks, bucketBurnTicks):
    fluid, got, plan = drainPlan(tanks)
    if fluid is None or got != DRAIN:
        return 0
    ticks = burnTicksOf(fluid[0], bucketBurnTicks)
    if ticks <= 0:
        return 0
    for tank, take in plan:
        left = int(tank.get("fluidAmount", 0) or 0) - take
        tank["fluidAmount"] = max(0, left)
        if left <= 0:
            tank["fluidName"] = ""
            tank["fluidAux"] = 0
    return ticks


def registerBlocks(ext):
    from ..CreateSDK.FuelTanks import BLOCK_BEHAVIOURS, BLOCK_COMPONENTS
    ext.registerBlock(FUEL_TANK, components=list(BLOCK_COMPONENTS[MAIN_TANK]),
                      behaviours=list(BLOCK_BEHAVIOURS.get(MAIN_TANK, [])))
