# -*- coding: utf-8 -*-

import time

from ..QuModLibs.Client import Call, clientApi, levelId
from ..QuModLibs.UI import ScreenNodeWrapper
from ..Shared import TagCycles
from .EventListen import listenClientEvent

compFactory = clientApi.GetEngineCompFactory()
UI_KEY = "main"
UI_DEF = "railwaysCycleMenu.main"
ROOT = "/variables_button_mappings_and_controls/safezone_screen_matrix/inner_matrix/safezone_screen_panel/root_screen_panel"
SLOTS = 10
SLOT_HALF = 12
_OPEN_DEBOUNCE = 0.5
_STATES = ("default", "hover", "pressed")
_state = {"registered": False, "group": None, "openedAt": 0.0}


def _utf8(text):
    return text if isinstance(text, str) else text.encode("utf-8")


def _text(key, fallback):
    found = compFactory.CreateGame(levelId).GetChinese(key)
    return _utf8(found) if found and found != key else fallback


def slotPath(index):
    return "%s/slots/slot%d" % (ROOT, index)


def heldGroup():
    playerId = clientApi.GetLocalPlayerId()
    enum = clientApi.GetMinecraftEnum().ItemPosType
    itemComp = compFactory.CreateItem(playerId)
    for posType in (enum.CARRIED, enum.OFFHAND):
        group = TagCycles.groupOf((itemComp.GetPlayerItem(posType, 0) or {}).get("newItemName"))
        if group:
            return group
    return None


def openMenu(group):
    now = time.time()
    if now - _state["openedAt"] < _OPEN_DEBOUNCE:
        return
    _state["openedAt"] = now
    _state["group"] = group
    if not _state["registered"]:
        RailwaysCycleMenuUi.registerUI(UI_KEY, UI_DEF)
        _state["registered"] = True
    RailwaysCycleMenuUi.pushScreen(UI_KEY, {})


def menuNode():
    return RailwaysCycleMenuUi.getUiNode(UI_KEY) if _state["registered"] else None


class RailwaysCycleMenuUi(ScreenNodeWrapper):

    def __init__(self, namespace, name, param):
        ScreenNodeWrapper.__init__(self, namespace, name, param)
        self._group = None
        self._members = ()
        self._count = TagCycles.MIN_SLOTS
        self._openedAt = time.time()
        self._placed = -1.0
        self._hovered = None

    def Create(self):
        self._openedAt = time.time()
        self._group = _state["group"]
        self._members = TagCycles.membersOf(self._group)
        self._count = min(SLOTS, TagCycles.slotCount(len(self._members)))
        self._label(ROOT + "/title", _text(TagCycles.titleKey(self._group), "") if self._group else "")
        self._label(ROOT + "/tip", "")
        for index in range(SLOTS):
            self._setupSlot(index)
        self._place(0.0)

    def Update(self):
        progress = TagCycles.openProgress(time.time() - self._openedAt)
        if progress != self._placed:
            self._place(progress)


    def _control(self, path):
        return self.GetBaseUIControl(path)

    def _label(self, path, text):
        control = self._control(path)
        if control:
            control.asLabel().SetText(text)

    def _setVisible(self, path, visible):
        control = self._control(path)
        if control:
            control.SetVisible(bool(visible))

    def _setupSlot(self, index):
        path = slotPath(index)
        control = self._control(path)
        if not control:
            return
        control.SetVisible(index < self._count)
        filled = index < len(self._members)
        self._setVisible(path + "/item", filled)
        self._setVisible(path + "/empty", not filled)
        for state in _STATES:
            self._setVisible("%s/%s" % (path, state), filled)
        if not filled:
            return
        renderer = self._control(path + "/item")
        if renderer:
            renderer.asItemRenderer().SetUiItem(self._members[index], 0, False)
        button = control.asButton()
        button.AddTouchEventParams({"isSwallow": True})
        button.SetButtonTouchUpCallback(lambda args, i=index: self._select(i))
        button.AddHoverEventParams()
        hover = getattr(self, "OnSlot%dHover" % index)
        button.SetButtonHoverInCallback(hover)
        button.SetButtonHoverOutCallback(hover)

    def _place(self, progress):
        self._placed = progress
        for index in range(self._count):
            control = self._control(slotPath(index))
            if control:
                x, y = TagCycles.slotOffset(index, self._count, progress)
                control.SetPosition((x - SLOT_HALF, y - SLOT_HALF))


    def _onHover(self, index, args):
        if args.get("isHoverIn"):
            self._hovered = index
            name = self._members[index]
            self._label(ROOT + "/tip", _text("tile.%s.name" % name, name.split(":", 1)[-1]))
        elif self._hovered == index:
            self._hovered = None
            self._label(ROOT + "/tip", "")

    def _select(self, index):
        if index < len(self._members):
            Call("RailwaysSelectCycleItem", self._members[index])
        self.popScreen()


def _hoverMethod(index):
    def method(self, args):
        self._onHover(index, args)
    method.__name__ = "OnSlot%dHover" % index
    return method


for _index in range(SLOTS):
    setattr(RailwaysCycleMenuUi, "OnSlot%dHover" % _index, _hoverMethod(_index))


def _onKeyPress(args):
    if args.get("screenName") != "hud_screen" or str(args.get("key")) != TagCycles.LEFT_ALT \
            or str(args.get("isDown")) != "1":
        return
    group = heldGroup()
    if group:
        openMenu(group)


def registerTagCyclesClient(ctx):
    from ..CreateSDK.ClientInteractions import isShifting

    def claim(eventName, args):
        if eventName != "ClientItemTryUseEvent" or not isShifting():
            return False
        group = TagCycles.groupOf((args.get("itemDict") or {}).get("newItemName"))
        if not group:
            return False
        openMenu(group)
        return True

    listenClientEvent("OnKeyPressInGame", _onKeyPress)
    ctx.ext.handsOn.registerUseClaim(claim)
