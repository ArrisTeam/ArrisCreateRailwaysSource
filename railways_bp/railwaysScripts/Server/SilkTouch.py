# -*- coding: utf-8 -*-

from ..ArrisKit.Server.SilkTouch import SilkTouchDrops
from ..Shared.Palettes import COLORS, CUBE_STYLES, NAMESPACE, blockOf
from .EventListen import listenServerEvent

KEEPS = frozenset(blockOf(style, color) for style in CUBE_STYLES if style.endswith("_window") for color in COLORS)


def _isOwn(blockName):
    return blockName.startswith(NAMESPACE + ":")


def deployerDrops(drop):
    return [{"newItemName": drop.blockName, "newAuxValue": 0, "count": 1}] if drop.silkTouch else None


def registerSilkTouch(ctx):
    drops = SilkTouchDrops(_isOwn, KEEPS)
    listenServerEvent("ServerPlayerTryDestroyBlockEvent", drops.onTryDestroy)
    listenServerEvent("DestroyBlockEvent", drops.onDestroyed)
    if ctx.hasCapability("deployer_block_drops"):
        for blockName in KEEPS:
            ctx.ext.deployers.registerBlockDrops(blockName, deployerDrops)
