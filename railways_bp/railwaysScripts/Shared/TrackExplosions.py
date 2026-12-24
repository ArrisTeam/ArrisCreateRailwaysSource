# -*- coding: utf-8 -*-

CREEPER = "minecraft:creeper"
CHARGED_CREEPER = "minecraft:creeper/charged"
GHAST_FIREBALL = "minecraft:fireball"
GHAST = "minecraft:ghast"
WITHER = "minecraft:wither"
SPARES_TRACKS = frozenset((CREEPER, CHARGED_CREEPER, GHAST_FIREBALL, GHAST))
POWERS = {
    CREEPER: 3.0,
    CHARGED_CREEPER: 6.0,
    "minecraft:ender_crystal": 6.0,
    WITHER: 7.0,
}
OWNED = frozenset((GHAST_FIREBALL, "minecraft:ender_crystal", "minecraft:tnt", "minecraft:tnt_minecart", "minecraft:wither_skull",
                   "minecraft:wither_skull_dangerous", "minecraft:wind_charge_projectile", "minecraft:breeze_wind_charge_projectile"))
SELF_BLASTING = OWNED | frozenset((CREEPER, CHARGED_CREEPER))
NEARBY = SELF_BLASTING | frozenset((WITHER,))
_NOTHING = frozenset(("minecraft:air", "minecraft:water", "minecraft:flowing_water", "minecraft:lava", "minecraft:flowing_lava"))


def keepChance(source):
    power = POWERS.get(source)
    return 1.0 / power if power else None


def isWitness(name):
    return bool(name) and name.startswith("minecraft:") and name not in _NOTHING


def nearest(center, found):
    if not found:
        return None
    return min(found, key=lambda item: (item[1][0] - center[0]) ** 2 + (item[1][2] - center[2]) ** 2)[0]
