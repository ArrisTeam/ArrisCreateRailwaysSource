# -*- coding: utf-8 -*-

from ..CreateSDK.BlockFx import playValueSettingsFeedbackSound
from ..CreateSDK.ServerInteractions import _registerHandler, checkCooldown
from ..CreateSDK.SlidingDoorWorld import setDoorMode, storedModeAt, wrenchTargetPos, writeStates
from ..CreateSDK.Wrenching import mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Doors
from .HandSwing import NO_SWING

compFactory = serverApi.GetEngineCompFactory()
WRENCH_PRIORITY = 60
PANEL_BLOCK = "create:sliding_door_panel"


def registerDoors(ctx):
    Doors.registerDoors(ctx)
    _registerHandler(WRENCH_PRIORITY, _isWrenchOnDoor, _wrench)


def registerDoorClipboard(ctx):
    if ctx.hasCapability("door_mode_clipboard"):
        return
    for name in sorted(Doors.LOWER_BLOCKS):
        ctx.ext.clipboard.registerSettings(name, Doors.CLIPBOARD_KEYS, _copyMode, _pasteMode)


def _copyMode(ctx):
    if ctx["entityId"] is not None:
        return None
    return Doors.clipboardValue(storedModeAt(ctx["pos"], ctx["dimensionId"]))


def _pasteMode(ctx, values):
    mode = Doors.clipboardMode(values)
    if mode is None or ctx["entityId"] is not None or not mayBuild(serverApi, ctx["playerId"]):
        return False
    pos, dimensionId = ctx["pos"], ctx["dimensionId"]
    changed = storedModeAt(pos, dimensionId) != mode
    if not setDoorMode(pos, dimensionId, mode):
        return False
    if changed:
        playValueSettingsFeedbackSound(pos, dimensionId=dimensionId)
    return True


def _isWrenchOnDoor(ctx):
    return (ctx.handItemName == Doors.WRENCH and not ctx.sneaking
            and (Doors.isDoor(ctx.blockName) or ctx.blockName == PANEL_BLOCK))


def _wrench(ctx):
    lowerPos = wrenchTargetPos(tuple(ctx.blockPos), ctx.dimensionId)
    if lowerPos is None:
        return None
    lower = compFactory.CreateBlockInfo(levelId).GetBlockNew(lowerPos, ctx.dimensionId) or {}
    if lower.get("name") not in Doors.LOWER_BLOCKS or not mayBuild(serverApi, ctx.playerId):
        return None
    if not checkCooldown(ctx.playerId, lowerPos):
        return NO_SWING
    states = compFactory.CreateBlockState(levelId).GetBlockStates(lowerPos, ctx.dimensionId) or {}
    writeStates(lowerPos, ctx.dimensionId, {Doors.STATE_WINDOWED: not states.get(Doors.STATE_WINDOWED)})
    return True
