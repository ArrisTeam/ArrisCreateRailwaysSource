# -*- coding: utf-8 -*-

from ..CreateSDK.HarvestToolCheck import _isHarvestTool
from ..QuModLibs.Server import serverApi
from ..Shared import ConductorVents, Flywheels, TrackBuffers
from ..Shared.Buffers import COPYCAT_HEADSTOCKS, PICKAXE_OR_AXE
from ..Shared.PortableFuelInterface import FUEL_INTERFACE
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()
_copycats = set()


def needsPickaxeOrAxe(name):
    return name in PICKAXE_OR_AXE or Flywheels.isFlywheel(name) or name in TrackBuffers.STYLES \
        or name in _copycats or name == FUEL_INTERFACE


def _onTryDestroy(args):
    if args.get("cancel") or not needsPickaxeOrAxe(args.get("fullName", "")):
        return
    playerId = args.get("playerId")
    if not playerId:
        return
    itemComp = compFactory.CreateItem(playerId)
    if not _isHarvestTool(itemComp.GetPlayerItem(0, itemComp.GetSelectSlotId(), True)):
        args["spawnResources"] = False


def deployerDrops(drop):
    tool = getattr(drop, "usedTool", drop.tool)
    return None if tool is None or _isHarvestTool(tool) else []


def registerHarvestTools(ctx):
    if not ctx.hasCapability("copycat_material_harvest"):
        _copycats.update(COPYCAT_HEADSTOCKS)
        _copycats.update(ConductorVents.VENTS)
    listenServerEvent("ServerPlayerTryDestroyBlockEvent", _onTryDestroy)
    if ctx.hasCapability("deployer_block_drops"):
        for name in PICKAXE_OR_AXE | Flywheels.BLOCKS | frozenset(TrackBuffers.STYLES) | frozenset((FUEL_INTERFACE,)):
            ctx.ext.deployers.registerBlockDrops(name, deployerDrops)
