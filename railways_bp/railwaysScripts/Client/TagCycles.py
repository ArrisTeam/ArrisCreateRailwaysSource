# -*- coding: utf-8 -*-

import time

from ..CreateSDK.ClientInteractions import isShifting
from ..CreateSDK.TagCyclesClient import claimsKey, getInputMode, getPointerPos, links
from ..QuModLibs.Client import Call, clientApi, levelId
from ..QuModLibs.UI import ScreenNodeWrapper
from ..Shared import TagCycles
from .EventListen import listenClientEvent

compFactory = clientApi.GetEngineCompFactory()
ViewBinder = clientApi.GetViewBinderCls()
UI_KEY = "main"
UI_DEF = "railwaysCycleMenu.main"
ROOT = "/variables_button_mappings_and_controls/safezone_screen_matrix/inner_matrix/safezone_screen_panel/root_screen_panel"
CATCHER = ROOT + "/catcher"
SLOTS = 10
SLOT_HALF = 12
FORCE_FRAMES = 5
INPUT_MOUSE = 0
_OPEN_DEBOUNCE = 0.5
_REPEAT_SECONDS = 0.6
_state = {"registered": False, "group": None, "openedAt": 0.0, "byKey": False, "keyDownAt": None}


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


def openMenu(group, byKey):
    now = time.time()
    if not byKey and now - _state["openedAt"] < _OPEN_DEBOUNCE:
        return
    _state.update(openedAt=now, group=group, byKey=byKey)
    if not _state["registered"]:
        RailwaysCycleMenuUi.registerUI(UI_KEY, UI_DEF)
        _state["registered"] = True
    RailwaysCycleMenuUi.pushScreen(UI_KEY, {})


def menuNode():
    return RailwaysCycleMenuUi.getUiNode(UI_KEY) if _state["registered"] else None


class RailwaysCycleMenuUi(ScreenNodeWrapper):

    def __init__(self, namespace, name, param):
        ScreenNodeWrapper.__init__(self, namespace, name, param)
        self._members = ()
        self._count = TagCycles.MIN_SLOTS
        self._openedAt = time.time()
        self._byKey = False
        self._closed = False
        self._placed = -1.0
        self._pointed = None
        self._scrolled = 0
        self._scrolling = False
        self._shown = None
        self._frames = 0

    def Create(self):
        self._openedAt = time.time()
        self._byKey = _state["byKey"]
        group = _state["group"]
        self._members = TagCycles.membersOf(group)
        self._count = min(SLOTS, TagCycles.slotCount(len(self._members)))
        self._label(ROOT + "/title", _text(TagCycles.titleKey(group), "") if group else "")
        self._onClick(CATCHER, lambda args: self._click(None, args))
        for index in range(SLOTS):
            self._setupSlot(index)
        self._place(0.0)
        self._show()

    def Update(self):
        if self._byKey and _state["keyDownAt"] is None:
            self.close()
            return
        self._frames += 1
        progress = TagCycles.openProgress(time.time() - self._openedAt)
        if progress != self._placed:
            self._place(progress)
        if getInputMode() == INPUT_MOUSE:
            self._point()
        if self._frames <= FORCE_FRAMES:
            self._shown = None
        self._show()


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

    def _onClick(self, path, callback):
        control = self._control(path)
        if not control:
            return None
        button = control.asButton()
        button.AddTouchEventParams({"isSwallow": True})
        button.SetButtonTouchUpCallback(callback)
        return button

    def _setupSlot(self, index):
        path = slotPath(index)
        button = self._onClick(path, lambda args: self._click(index, args))
        if button is None:
            return
        self._setVisible(path, index < self._count)
        filled = index < len(self._members)
        for child, visible in (("bg", filled), ("item", filled), ("empty", not filled), ("highlight", False)):
            self._setVisible("%s/%s" % (path, child), visible)
        if filled:
            self._control(path + "/item").asItemRenderer().SetUiItem(self._members[index], 0, False)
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

    def _show(self):
        selected = self._selected()
        if selected == self._shown and self._shown is not None:
            return
        self._shown = selected
        for index in range(len(self._members)):
            self._setVisible(slotPath(index) + "/highlight", index == selected)
        name = self._members[selected] if selected >= 0 else None
        self._label(ROOT + "/tip", _text("tile.%s.name" % name, name.split(":", 1)[-1]) if name else "")


    def _selected(self):
        index = self._scrolled if self._scrolling else self._pointed
        return index if index is not None and index < len(self._members) else -1

    def _offset(self, position):
        ring = self._control(ROOT + "/slots")
        centre = ring.GetGlobalPosition() if ring else None
        if not centre or not position or None in tuple(position):
            return None
        return position[0] - centre[0], position[1] - centre[1]

    def _point(self):
        offset = self._offset(getPointerPos())
        if offset is None:
            return
        if offset[0] ** 2 + offset[1] ** 2 > TagCycles.SCROLL_SQR:
            self._scrolling = False
        self._pointed = TagCycles.pointedSlot(offset[0], offset[1], self._count)

    def scroll(self, delta):
        offset = self._offset(getPointerPos())
        if offset is None or offset[0] ** 2 + offset[1] ** 2 > TagCycles.SCROLL_SQR:
            return
        self._scrolling = True
        self._scrolled = TagCycles.scrolledSlot(self._scrolled, delta, self._count, len(self._members))
        self._show()

    def _onHover(self, index, args):
        if getInputMode() == INPUT_MOUSE:
            return
        if args.get("isHoverIn"):
            self._pointed = index
        elif self._pointed == index:
            self._pointed = None
        self._show()


    def _click(self, index, args):
        if self._closed:
            return
        if getInputMode() == INPUT_MOUSE:
            self._point()
            index = self._selected()
        elif index is None:
            offset = self._offset(((args or {}).get("TouchPosX"), (args or {}).get("TouchPosY")))
            index = TagCycles.pointedSlot(offset[0], offset[1], self._count) if offset else None
            if index is None and not self._byKey:
                self.close()
                return
        if index is not None and 0 <= index < len(self._members):
            Call("RailwaysSelectCycleItem", self._members[index])
            self.close()

    def openedByKey(self):
        return self._byKey

    @ViewBinder.binding(ViewBinder.BF_ButtonClickUp, "#railways_cycle_menu_close")
    def OnCancel(self, args):
        self.close()

    def close(self):
        if not self._closed:
            self._closed = True
            self.popScreen()


def _hoverMethod(index):
    def method(self, args):
        self._onHover(index, args)
    method.__name__ = "OnSlot%dHover" % index
    return method


for _index in range(SLOTS):
    setattr(RailwaysCycleMenuUi, "OnSlot%dHover" % _index, _hoverMethod(_index))


def toolboxTakesKey():
    if compFactory.CreateItem(clientApi.GetLocalPlayerId()).GetSlotId() not in links():
        return False
    return claimsKey(TagCycles.LEFT_ALT) if claimsKey else True


def freshPress(state, args):
    now = time.time()
    if str(args.get("isDown")) != "1":
        state["keyDownAt"] = None
        return False
    held = state["keyDownAt"] is not None and now - state["keyDownAt"] < _REPEAT_SECONDS
    state["keyDownAt"] = now
    return not held and args.get("screenName") == "hud_screen"


def sneakUseOpens(eventName):
    if eventName != "ClientItemTryUseEvent" or not isShifting():
        return False
    return getInputMode() != INPUT_MOUSE or bool(clientApi.IsTouchWithMouse())


def _onKeyPress(args):
    if str(args.get("key")) != TagCycles.LEFT_ALT:
        return
    fresh = freshPress(_state, args)
    if _state["keyDownAt"] is None:
        node = menuNode()
        if node and node.openedByKey():
            node.close()
        return
    group = heldGroup() if fresh else None
    if group and not toolboxTakesKey():
        openMenu(group, True)


def _onMouseWheel(args):
    node = menuNode()
    if node:
        node.scroll(1 if str(args.get("direction")) == "1" else -1)


def _claim(eventName, args):
    group = TagCycles.groupOf((args.get("itemDict") or {}).get("newItemName"))
    if not group or not sneakUseOpens(eventName):
        return False
    openMenu(group, False)
    return True


def registerTagCyclesClient(ctx):
    listenClientEvent("OnKeyPressInGame", _onKeyPress)
    listenClientEvent("MouseWheelClientEvent", _onMouseWheel)
    ctx.ext.handsOn.registerUseClaim(_claim)
