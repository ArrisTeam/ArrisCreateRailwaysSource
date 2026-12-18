# -*- coding: utf-8 -*-

from ..CreateSDK.Log import diagnostic
from ..Shared import PaintPitchers, PaintProjectiles


def registerProjectiles(ctx):
    result = ctx.ext.potatoCannon.registerAmmoType(PaintProjectiles.AMMO_TYPE, PaintProjectiles.ammoSpec())
    if not (result or {}).get("ok"):
        diagnostic("paint pitcher ammo not registered: %s" % (result or {}).get("error"))


def registerBlobs(ctx):
    for itemName in PaintPitchers.FILLED:
        result = ctx.ext.registerItemDisplayEntity(itemName, PaintProjectiles.BLOB_ENTITY, blobMolang,
                                                   contexts=("projectile",))
        if not (result or {}).get("ok"):
            diagnostic("paint blob display not registered for %s: %s" % (itemName, (result or {}).get("error")))


def blobMolang(itemDict, context):
    return {PaintProjectiles.BLOB_VARIABLE: PaintProjectiles.blobIndex((itemDict or {}).get("newItemName"))}
