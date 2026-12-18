# -*- coding: utf-8 -*-

from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.GlueHighlightClient import _aimedBlock, _createClusterSfx, _destroySfxList, isGlueItem
from ..QuModLibs.Client import AllowCall, Call, clientApi
from .EventListen import listenClientEvent

SPRINT_KEY = "17"
COLOR = (0x41 / 255.0, 0xbd / 255.0, 0xc6 / 255.0, 0.8)
REQUEST_TICKS = 10
LINGER_TICKS = 10
SYSTEM_PRIORITY = 552
_WALK_SNEAK = clientApi.GetMinecraftEnum().WalkState.Sneak
_state = {"sprint": False, "wanted": None, "requested": None, "cooldown": 0, "shown": None, "sfx": [], "linger": 0}


def registerGlueHighlightClient(ctx):
    listenClientEvent("OnKeyPressInGame", _onGlueSprintKey)
    registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysGlueHighlightSystem)


def _onGlueSprintKey(args):
    if str((args or {}).get("key")) == SPRINT_KEY:
        _state["sprint"] = str((args or {}).get("isDown")) == "1"


def wantedPos(sprint, sneaking, itemName, aimed):
    if not sprint or sneaking or not itemName or not isGlueItem(itemName) or aimed is None:
        return None
    return tuple(int(v) for v in aimed)


def _heldItemName():
    item = clientApi.GetEngineCompFactory().CreateItem(clientApi.GetLocalPlayerId()).GetCarriedItem()
    return (item or {}).get("newItemName") if (item or {}).get("count", 0) > 0 else None


def tick(wanted):
    _state["wanted"] = wanted
    if wanted is None:
        if _state["sfx"]:
            _state["linger"] -= 1
            if _state["linger"] <= 0:
                hide()
        _state["requested"] = None
        return
    _state["linger"] = LINGER_TICKS
    _state["cooldown"] -= 1
    if wanted != _state["requested"] or _state["cooldown"] <= 0:
        _state["requested"] = wanted
        _state["cooldown"] = REQUEST_TICKS
        Call("RailwaysGlueGroup", list(wanted))


@AllowCall
def RailwaysGlueGroupReply(data):
    pos = tuple(int(v) for v in (data or {}).get("pos") or ())
    if pos != _state["wanted"]:
        return
    cluster = (data or {}).get("cluster")
    if not cluster:
        hide()
        return
    cells = frozenset(tuple(int(v) for v in cell) for cell in cluster)
    if cells == _state["shown"]:
        return
    hide()
    _state["sfx"] = list(_createClusterSfx(set(cells), COLOR) or [])
    _state["shown"] = cells
    _state["linger"] = LINGER_TICKS


def hide():
    if _state["sfx"]:
        _destroySfxList(_state["sfx"])
    _state["sfx"] = []
    _state["shown"] = None
    _state["linger"] = 0


class RailwaysGlueHighlightSystem(System):
    requiredComponents = []

    def update(self, dt=0):
        if not _state["sprint"] and not _state["sfx"] and _state["wanted"] is None:
            return
        aimed = _aimedBlock() if _state["sprint"] else None
        tick(wantedPos(_state["sprint"], clientApi.GetWalkState() == _WALK_SNEAK, _heldItemName(), aimed))
