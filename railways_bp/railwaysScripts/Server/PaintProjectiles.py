# -*- coding: utf-8 -*-

from ..ArrisKit.Server.PlayerItems import giveItemToPlayer
from ..CreateSDK.Log import diagnostic
from ..CreateSDK.Replaceable import VANILLA_REPLACEABLE_BLOCKS
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Doors, PaintProjectiles
from .CopycatPaint import copycatMaterial, repaintCopycat
from .HingedDoors import repaintOtherHalf

compFactory = serverApi.GetEngineCompFactory()
_CREATIVE = 1


def registerProjectiles(ctx):
    result = ctx.ext.potatoCannon.registerAmmoType(PaintProjectiles.AMMO_TYPE, PaintProjectiles.ammoSpec())
    if not (result or {}).get("ok"):
        diagnostic("paint pitcher ammo not registered: %s" % (result or {}).get("error"))
        return
    if not ctx.hasCapability("potato_cannon_hooks"):
        diagnostic("main pack has no potato cannon hooks: paint pitchers fire whole and do not paint")
        return
    ctx.ext.potatoCannon.onFired(PaintProjectiles.AMMO_TYPE, _onFired)
    ctx.ext.potatoCannon.onImpact(PaintProjectiles.AMMO_TYPE, _onImpact)


def _onFired(ctx):
    used, rest = PaintProjectiles.splitShot(ctx.get("ammo"))
    playerId = ctx.get("shooter")
    consumed = ctx.get("consumed")
    if consumed is None:
        consumed = compFactory.CreateGame(levelId).GetPlayerGameType(playerId) != _CREATIVE
    if consumed and rest is not None:
        _putBack(playerId, ctx.get("slot"), rest, ctx.get("dimension"))
    return {"levels": used}


def _putBack(playerId, slot, item, dimensionId):
    itemComp = compFactory.CreateItem(playerId)
    if slot is not None:
        where = (int(slot[0]), int(slot[1]))
        current = itemComp.GetPlayerItem(where[0], where[1])
        if not current or current.get("count", 0) <= 0:
            itemComp.SetPlayerAllItems({where: item})
            return
    giveItemToPlayer(playerId, item, dimensionId)


def _onImpact(ctx):
    block = ctx.get("block")
    color = PaintProjectiles.paintColor((ctx.get("item") or {}).get("newItemName"))
    if block is None or color is None:
        return False
    hitPos = (int(block[0]), int(block[1]), int(block[2]))
    splash(ctx.get("dimension"), hitPos, ctx.get("face"), color, PaintProjectiles.payloadLevels(ctx.get("payload")))
    return True


def splash(dimensionId, hitPos, face, color, levels):
    blockInfo = compFactory.CreateBlockInfo(levelId)
    blocks = {}

    def blockAt(pos):
        if pos not in blocks:
            blocks[pos] = blockInfo.GetBlockNew(pos, dimensionId) or {}
        return blocks[pos]

    def paintName(pos):
        name = blockAt(pos).get("name")
        material = copycatMaterial(pos, dimensionId, name)
        return material["blockName"] if material else name

    def repaint(pos, name):
        old = blockAt(pos)
        material = copycatMaterial(pos, dimensionId, old.get("name"))
        if material is not None:
            return repaintCopycat(pos, dimensionId, material, name)
        if not blockInfo.SetBlockNew(pos, {"name": name, "aux": old.get("aux", 0)}, 0, dimensionId):
            return False
        other = repaintOtherHalf(pos, dimensionId, old.get("name"), name)
        if other is not None:
            blocks.pop(other, None)
        return True

    painted = 0
    paintPos, lowerName = Doors.paintTarget(hitPos, blockAt(hitPos).get("name"))
    if blockAt(paintPos).get("name") != lowerName:
        paintPos = hitPos
    newName, hitColor = PaintProjectiles.hitRepaint(paintName(paintPos), color)
    if levels <= 0:
        return painted
    if newName is not None and repaint(paintPos, newName):
        painted += 1
        if painted >= levels:
            return painted
        blocks.pop(paintPos)
    source = PaintProjectiles.splashSource(hitPos, face)
    targets = PaintProjectiles.splashTargets(source, hitPos, color, hitColor, paintName, _replaceable)
    for pos, name in targets:
        if painted >= levels:
            break
        if repaint(pos, name):
            painted += 1
    return painted


def _replaceable(blockName):
    return not blockName or blockName in VANILLA_REPLACEABLE_BLOCKS
