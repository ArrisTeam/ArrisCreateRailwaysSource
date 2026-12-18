# -*- coding: utf-8 -*-

from ..CreateSDK.ScheduleInstructions import _cleanItem, _itemLabel, _text, limitWildcards, registerInstructionType
from ..Shared import ScheduleInstructions


def registerScheduleInstructionsClient(ctx):
    registerInstructionType(ScheduleInstructions.WAYPOINT, ScheduleInstructions.waypointSpec(limitWildcards, _text))
    registerInstructionType(ScheduleInstructions.REDSTONE_LINK, ScheduleInstructions.redstoneSpec(_cleanItem, _itemLabel))
