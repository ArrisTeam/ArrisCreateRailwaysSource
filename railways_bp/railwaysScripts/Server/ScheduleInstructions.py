# -*- coding: utf-8 -*-

from ..CreateSDK.ScheduleInstructions import _cleanItem, _itemLabel, _text, limitWildcards, registerInstructionType
from ..CreateSDK.ScheduleInstructionsServer import COMPLETED_HOOKS
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import ScheduleInstructions

compFactory = serverApi.GetEngineCompFactory()
_ext = [None]


def startRedstoneLink(runtime, data):
    target = ScheduleInstructions.pulseTarget(runtime.train)
    frequency = list(data.get("Frequency") or []) + [None, None]
    if target is not None and _ext[0] is not None:
        dimensionId, pos = target
        handle = _ext[0].redstone.addTransmitter(frequency[0], frequency[1], pos, dimensionId,
                                                 strength=ScheduleInstructions.power(data))
        compFactory.CreateGame(levelId).AddTimer(ScheduleInstructions.PULSE_TICKS / 20.0, handle.remove)
    runtime.advance()
    return None


def discardCompleted(runtime):
    if runtime.isAutoSchedule:
        runtime.discardSchedule()


def registerScheduleInstructions(ctx):
    _ext[0] = ctx.ext
    if ctx.hasCapability("train_schedule_completed_hook"):
        COMPLETED_HOOKS.append(discardCompleted)
    registerInstructionType(ScheduleInstructions.WAYPOINT, ScheduleInstructions.waypointSpec(limitWildcards, _text))
    registerInstructionType(ScheduleInstructions.REDSTONE_LINK,
                            ScheduleInstructions.redstoneSpec(_cleanItem, _itemLabel, start=startRedstoneLink))
