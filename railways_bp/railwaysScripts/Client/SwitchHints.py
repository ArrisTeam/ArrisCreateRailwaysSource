# -*- coding: utf-8 -*-

from ..CreateSDK.Ecs import System, registerSystem
from ..QuModLibs.Client import AllowCall, Call, clientApi, levelId
from ..Shared import SwitchHints, Switches

SYSTEM_PRIORITY = 552
IDLE_CHECK_TICKS = 4
compFactory = clientApi.GetEngineCompFactory()
_state = {"boxes": [], "lines": [], "received": None}


def registerSwitchHintsClient(ctx):
    registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysSwitchHints)


@AllowCall
def RailwaysSwitchHintsReply(data):
    _state["boxes"], _state["lines"] = SwitchHints.parseReply(data)
    _state["received"] = "fresh"


def _holdingSwitch():
    itemComp = compFactory.CreateItem(clientApi.GetLocalPlayerId())
    carried = itemComp.GetCarriedItem() or {}
    if carried.get("newItemName") in Switches.BLOCKS:
        return True
    offhand = itemComp.GetPlayerItem(clientApi.GetMinecraftEnum().ItemPosType.OFFHAND, 0) or {}
    return offhand.get("newItemName") in Switches.BLOCKS


def _pointingAtSwitch():
    pick = compFactory.CreateCamera(levelId).PickFacing() or {}
    if pick.get("type") != "Block":
        return False
    block = compFactory.CreateBlockInfo(levelId).GetBlock((int(pick["x"]), int(pick["y"]), int(pick["z"]))) or (None, 0)
    return block[0] in Switches.BLOCKS


class RailwaysSwitchHints(System):
    requiredComponents = []

    def __init__(self, world):
        super(RailwaysSwitchHints, self).__init__(world)
        self._tick = 0
        self._asked = None
        self._fresh = -SwitchHints.STALE_TICKS - 1

    def update(self, dt=0):
        self._tick += 1
        if self._asked is None and self._tick % IDLE_CHECK_TICKS:
            return
        holding = _holdingSwitch()
        if not holding and not _pointingAtSwitch():
            self._asked = None
            return
        if self._asked is None or self._tick - self._asked[0] >= SwitchHints.QUERY_INTERVAL or self._asked[1] != holding:
            Call(SwitchHints.REQUEST, holding)
            self._asked = (self._tick, holding)
        if _state["received"] == "fresh":
            _state["received"] = None
            self._fresh = self._tick
        if self._tick - self._fresh > SwitchHints.STALE_TICKS:
            return
        outline = self._world.getSystem("OutlineSystem")
        if outline is not None:
            draw(outline, _state["boxes"] if holding else [], _state["lines"])


def draw(outline, boxes, lines):
    for index, (lo, hi, color) in enumerate(boxes):
        outline.showAabbOutline("railways_switch_hint_box_%d" % index, lo, hi, color, SwitchHints.LINE_WIDTH)
    for index, (start, end, active) in enumerate(lines):
        color = SwitchHints.ACTIVE_COLOR if active else SwitchHints.OTHER_COLOR
        outline.showSegment("railways_switch_hint_line_%d" % index, start, end, color)
