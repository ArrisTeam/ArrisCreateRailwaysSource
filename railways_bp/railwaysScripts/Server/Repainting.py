# -*- coding: utf-8 -*-

import random

from ..ArrisKit.Server.WorldFx import particleAt, playWorldSound
from ..CreateSDK.ItemTags import getCustomTags
from ..CreateSDK.Placements import isShifting
from ..CreateSDK.ServerInteractions import _registerHandler
from ..CreateSDK.SlidingDoorWorld import wrenchTargetPos
from ..CreateSDK.Wrenching import mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Doors, Palettes, Repainting
from .CopycatPaint import bindHost, copycatMaterial, isCopycat, repaintCopycat
from .EventListen import listenServerEvent
from .HandSwing import swing
from .HingedDoors import repaintOtherHalf

compFactory = serverApi.GetEngineCompFactory()

_INVENTORY, _OFFHAND = 0, 1
_CREATIVE = 1
SANDING_SOUND = "create.sanding_short"
SCRAPE_PARTICLE = "create:copper_scrape"
DOOR_PANEL = "create:sliding_door_panel"
_sandpapers = {}


def registerRepainting(ctx):
    bindHost(ctx)
    listenServerEvent("ServerItemUseOnEvent", _onItemUseOn)
    _registerHandler(0, _isPaintTarget, _deployerUse, deployerUsable=True)


def isSandpaper(itemName):
    if not itemName:
        return False
    if itemName not in _sandpapers:
        info = compFactory.CreateItem(levelId).GetItemBasicInfo(itemName, 0) or {}
        tags = set(info.get("tags") or ()) | set(getCustomTags(itemName))
        _sandpapers[itemName] = Repainting.SANDPAPER_TAG in tags
    return _sandpapers[itemName]


def _blockAt(pos, dimensionId):
    return compFactory.CreateBlockInfo(levelId).GetBlockNew(pos, dimensionId) or {}


def doorHalf(pos, dimensionId, blockName):
    lower = wrenchTargetPos(pos, dimensionId) if blockName == DOOR_PANEL else None
    if lower is None:
        return pos, blockName
    half = (lower[0], pos[1], lower[2])
    return half, _blockAt(half, dimensionId).get("name")


def _paintTarget(pos, dimensionId, block):
    target, name = Doors.paintTarget(pos, block.get("name"))
    if target == tuple(pos):
        return target, block
    lower = _blockAt(target, dimensionId)
    return (target, lower) if lower.get("name") == name else (None, None)


def _paintable(blockName):
    return blockName in Palettes.BLOCKS or blockName in Doors.LOWER_OF


def _target(pos, dimensionId, blockName):
    if _paintable(blockName):
        target, block = _paintTarget(pos, dimensionId, _blockAt(pos, dimensionId))
        if target is None:
            return None
        return target, block.get("name"), lambda newName: _repaint(target, dimensionId, block, newName)
    material = copycatMaterial(pos, dimensionId, blockName)
    if material is None:
        return None
    return pos, material["blockName"], lambda newName: repaintCopycat(pos, dimensionId, material, newName)


def _repaint(pos, dimensionId, block, newName):
    if not compFactory.CreateBlockInfo(levelId).SetBlockNew(pos, {"name": newName, "aux": block.get("aux", 0)}, 0,
                                                            dimensionId):
        return False
    repaintOtherHalf(pos, dimensionId, block.get("name"), newName)
    return True


def _sandEffects(pos, dimensionId):
    center = (pos[0] + 0.5, pos[1] + 0.5, pos[2] + 0.5)
    playWorldSound(SANDING_SOUND, center, dimensionId, 1.0, 1.0 + (random.random() * 0.5 - 1.0) / 5.0)
    particleAt(dimensionId, center, SCRAPE_PARTICLE)


def _wearHeld(playerId, pos, dimensionId):
    itemComp = compFactory.CreateItem(playerId)
    slot = itemComp.GetSelectSlotId()
    durability = itemComp.GetItemDurability(_INVENTORY, slot)
    if durability is None:
        return
    if durability > 1:
        itemComp.SetItemDurability(_INVENTORY, slot, durability - 1)
        return
    itemComp.SetInvItemNum(slot, 0)
    playWorldSound("random.break", (pos[0] + 0.5, pos[1] + 0.5, pos[2] + 0.5), dimensionId)


def _brush(playerId, target, dimensionId):
    pos, name, apply = target
    itemComp = compFactory.CreateItem(playerId)
    offhand = itemComp.GetPlayerItem(_OFFHAND, 0, True)
    newName = Repainting.brushTarget(name, offhand)
    if newName is None or not apply(newName):
        return False
    if compFactory.CreateGame(levelId).GetPlayerGameType(playerId) != _CREATIVE:
        itemComp.SetPlayerAllItems({(_OFFHAND, 0): Repainting.spentPitcher(offhand)})
        _wearHeld(playerId, pos, dimensionId)
    return True


def _sand(playerId, target, dimensionId):
    pos, name, apply = target
    newName = Repainting.sandTarget(name)
    if newName is None or not apply(newName):
        return False
    _sandEffects(pos, dimensionId)
    if compFactory.CreateGame(levelId).GetPlayerGameType(playerId) != _CREATIVE:
        _wearHeld(playerId, pos, dimensionId)
    return True


def _onItemUseOn(args):
    if args.get("ret"):
        return
    itemName = (args.get("itemDict") or {}).get("newItemName")
    brush = itemName == Repainting.BRUSH
    if not brush and not isSandpaper(itemName):
        return
    playerId = args.get("entityId")
    dimensionId = args.get("dimensionId", 0)
    pos, blockName = doorHalf((int(args.get("x", 0)), int(args.get("y", 0)), int(args.get("z", 0))), dimensionId,
                              args.get("blockName"))
    if not mayBuild(serverApi, playerId) or (Repainting.opensFirst(blockName) and not isShifting(playerId)):
        return
    target = _target(pos, dimensionId, blockName)
    if target is None:
        return
    if _brush(playerId, target, dimensionId) if brush else _sand(playerId, target, dimensionId):
        args["ret"] = True
        swing(playerId)


def _isPaintTarget(ctx):
    return (ctx.deployer and not Repainting.opensFirst(ctx.blockName)
            and (_paintable(ctx.blockName) or isCopycat(ctx.blockName)))


def _deployerUse(ctx):
    if not isSandpaper(ctx.handItemName):
        return None
    target = _target(tuple(ctx.blockPos), ctx.dimensionId, ctx.blockName)
    newName = Repainting.sandTarget(target[1]) if target is not None else None
    if newName is None or not target[2](newName):
        return None
    _sandEffects(target[0], ctx.dimensionId)
    if ctx.deployerConsume is not None:
        ctx.deployerConsume(1)
    return True
