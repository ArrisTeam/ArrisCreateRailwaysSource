# -*- coding: utf-8 -*-

import time

from ..QuModLibs.Client import Call, clientApi, levelId
from ..QuModLibs.UI import ScreenNodeWrapper
from ..Shared import Bogeys
from ..Shared.TagCycles import LEFT_ALT
from .EventListen import listenClientEvent
from .TagCycles import freshPress, sneakUseOpens, toolboxTakesKey

compFactory = clientApi.GetEngineCompFactory()
ViewBinder = clientApi.GetViewBinderCls()

RAILWAY_CASING = "create:railway_casing"
UI_KEY = "main"
UI_DEF = "railwaysBogeyMenu.main"
ROOT = "/variables_button_mappings_and_controls/safezone_screen_matrix/inner_matrix/safezone_screen_panel/root_screen_panel"
WINDOW = ROOT + "/window"
ROWS = 6
SCROLL_TOP = 41
SCROLL_BOTTOM = 134
SCROLL_X = 11
SCROLL_ENABLED = (280, 0)
SCROLL_DISABLED = (288, 0)
NAME_UNITS = 12
SELECTED_NAME_UNITS = 27
NAME_TIPS = (WINDOW + "/name_tip/hover/tip/label", WINDOW + "/name_tip/pressed/tip/label")
PREVIEW_SCALE = 0.7
PREVIEW_ROTATION = (20.0, 45.0)
_OPEN_DEBOUNCE = 0.5
FAVORITES_CONFIG = "railways_bogey_favorites"
_CATEGORIES = list(Bogeys.MENU.items())
_state = {"registered": False, "category": 0, "scroll": 0, "selected": Bogeys.STANDARD_STYLE, "confirmed": None,
          "openedAt": 0.0, "keyDownAt": None}


def _text(value):
    return value.decode("utf-8") if isinstance(value, bytes) else value


def _shorten(title, limit=NAME_UNITS):
    text = _text(title)
    units = 0
    for index, char in enumerate(text):
        units += 2 if ord(char) > 0x2E80 else 1
        if units > limit:
            return (text[:max(0, index - 1)] + u"…").encode("utf-8") if isinstance(title, bytes) else \
                text[:max(0, index - 1)] + u"…"
    return title


def _loadFavorites():
    data = compFactory.CreateConfigClient(levelId).GetConfigData(FAVORITES_CONFIG, True) or {}
    return Bogeys.favoriteEntries(data.get("styles"))


def _saveFavorites(entries):
    compFactory.CreateConfigClient(levelId).SetConfigData(FAVORITES_CONFIG, {"styles": list(entries)}, True)


def _categoryCount():
    return len(_CATEGORIES) + 1


def _isFavorites(index):
    return index == len(_CATEGORIES)


def _categoryOf(entry):
    for index, (_key, (_title, entries)) in enumerate(_CATEGORIES):
        if entry in entries:
            return index
    return 0


class RailwaysBogeyMenuUi(ScreenNodeWrapper):

    def __init__(self, namespace, name, param):
        ScreenNodeWrapper.__init__(self, namespace, name, param)
        self._entries = []
        self._openedAt = time.time()
        self._cycle = []
        self._frame = -1

    def Create(self):
        self._openedAt = time.time()
        self._label(WINDOW + "/title", Bogeys.MENU_TITLE)
        casing = self._control(WINDOW + "/casing")
        if casing:
            casing.asItemRenderer().SetUiItem(RAILWAY_CASING, 0, False)
        self._onClick(WINDOW + "/category", self._onCategory)
        for row in range(ROWS):
            self._onClick("%s/row%d" % (WINDOW, row), lambda args, r=row: self._select(r))
        self._onClick(WINDOW + "/scroll_track", self._onScrollTrack)
        self._onClick(WINDOW + "/favorite", self._onFavorite)
        self._onClick(WINDOW + "/confirm", lambda args: self.popScreen())
        _state["category"] = _categoryOf(_state["selected"])
        self._showCategory(_state["category"], keepSelection=True)

    @ViewBinder.binding(ViewBinder.BF_ButtonClickUp, "#railways_bogey_menu_close")
    def OnCancel(self, args):
        self.popScreen()

    def Destroy(self):
        selected = _state["selected"]
        if selected is not None and selected != _state["confirmed"]:
            _state["confirmed"] = selected
            Call("RailwaysSelectBogeyStyle", Bogeys.menuStyleId(selected))

    def Update(self):
        if len(self._cycle) > 1:
            frame = int((time.time() - self._openedAt) / Bogeys.PREVIEW_CYCLE_SECONDS) % len(self._cycle)
            if frame != self._frame:
                self._renderPreview(frame)


    def _control(self, path):
        return self.GetBaseUIControl(path)

    def _label(self, path, text):
        control = self._control(path)
        if control:
            control.asLabel().SetText(text)

    def _onClick(self, path, callback):
        control = self._control(path)
        if not control:
            return
        button = control.asButton()
        button.AddTouchEventParams({"isSwallow": True})
        button.SetButtonTouchUpCallback(callback)

    def _upperHalf(self, path, args):
        control = self._control(path)
        touchY = (args or {}).get("TouchPosY")
        if not control or touchY is None:
            return False
        top = control.GetGlobalPosition()[1]
        return touchY < top + control.GetSize()[1] / 2.0


    def _onCategory(self, args):
        step = -1 if self._upperHalf(WINDOW + "/category", args) else 1
        self._showCategory((_state["category"] + step) % _categoryCount())
        compFactory.CreateCustomAudio(levelId).PlayCustomUIMusic("random.click", 0.4, 1.2, False)

    def _onFavorite(self, args):
        selected = _state["selected"]
        if selected is None:
            return
        favorites = Bogeys.toggledFavorites(_loadFavorites(), selected)
        _saveFavorites(favorites)
        compFactory.CreateCustomAudio(levelId).PlayCustomUIMusic("random.click", 0.5, 1.0, False)
        if _isFavorites(_state["category"]):
            self._entries = favorites
            _state["scroll"] = max(0, min(_state["scroll"], len(self._entries) - ROWS))
            self._refreshList()
        self._refreshSelection()

    def _onScrollTrack(self, args):
        self.scrollBy(-1 if self._upperHalf(WINDOW + "/scroll_track", args) else 1)

    def scrollBy(self, step):
        limit = max(0, len(self._entries) - ROWS)
        scroll = min(limit, max(0, _state["scroll"] + step))
        if scroll != _state["scroll"]:
            _state["scroll"] = scroll
            self._refreshList()

    def _showCategory(self, index, keepSelection=False):
        _state["category"] = index
        _state["scroll"] = 0
        if _isFavorites(index):
            title, entries = Bogeys.FAVORITES_TITLE, _loadFavorites()
        else:
            title, entries = _CATEGORIES[index][1]
        self._entries = list(entries)
        self._label(WINDOW + "/category/label", title)
        if keepSelection and _state["selected"] in self._entries:
            position = self._entries.index(_state["selected"])
            _state["scroll"] = max(0, min(position, len(self._entries) - ROWS))
        else:
            _state["selected"] = self._entries[0] if self._entries else None
        self._refreshList()
        self._refreshSelection()

    def _select(self, row):
        index = _state["scroll"] + row
        if index < len(self._entries):
            _state["selected"] = self._entries[index]
            compFactory.CreateCustomAudio(levelId).PlayCustomUIMusic("random.click", 0.5, 1.0, False)
            self._refreshSelection()


    def _refreshList(self):
        scroll = _state["scroll"]
        for row in range(ROWS):
            index = scroll + row
            entry = self._entries[index] if index < len(self._entries) else None
            icon = self._control("%s/icon%d" % (WINDOW, row))
            if icon:
                icon.SetVisible(entry is not None)
                if entry is not None:
                    icon.asImage().SetSprite(Bogeys.iconOf(entry))
            self._label("%s/name%d" % (WINDOW, row), _shorten(Bogeys.menuTitle(entry)) if entry is not None else "")
        bar = self._control(WINDOW + "/scrollbar")
        if bar:
            limit = len(self._entries) - ROWS
            image = bar.asImage()
            image.SetSpriteUV(SCROLL_ENABLED if limit > 0 else SCROLL_DISABLED)
            offset = float(scroll) / limit if limit > 0 else 0.0
            bar.SetPosition((SCROLL_X, SCROLL_TOP + int((SCROLL_BOTTOM - SCROLL_TOP) * offset)))

    def _refreshSelection(self):
        selected = _state["selected"]
        full = Bogeys.menuTitle(selected) if selected is not None else ""
        shown = _shorten(full, SELECTED_NAME_UNITS) if full else full
        self._label(WINDOW + "/selected_name", shown)
        nameTip = self._control(WINDOW + "/name_tip")
        if nameTip:
            nameTip.SetVisible(shown != full)
        for path in NAME_TIPS:
            self._label(path, full)
        gauges = Bogeys.gaugesOf(selected) if selected is not None else (False, False, False)
        for index, fits in enumerate(gauges):
            gauge = self._control("%s/gauge%d" % (WINDOW, index))
            if gauge:
                gauge.SetVisible(selected is not None)
                gauge.asImage().SetSprite(Bogeys.INDICATOR_GREEN if fits else Bogeys.INDICATOR_RED)
        heart = self._control(WINDOW + "/favorite_icon")
        if heart:
            heart.SetVisible(selected is not None)
            if selected is not None:
                heart.asImage().SetSprite(Bogeys.FAVORITED_ICON if selected in _loadFavorites() else Bogeys.FAVORITE_ICON)
        self._cycle = Bogeys.previewCycle(selected) if selected is not None else []
        self._frame = -1
        if self._cycle:
            self._renderPreview(int((time.time() - self._openedAt) / Bogeys.PREVIEW_CYCLE_SECONDS) % len(self._cycle))

    def _renderPreview(self, frame):
        self._frame = frame
        doll = self._control(WINDOW + "/preview")
        if not doll:
            return
        identifier, molang, scale = self._cycle[frame]
        doll.asNeteasePaperDoll().RenderEntity({
            "entity_identifier": identifier, "scale": PREVIEW_SCALE * scale, "render_depth": -15,
            "init_rot_x": PREVIEW_ROTATION[0], "init_rot_y": PREVIEW_ROTATION[1], "molang_dict": molang,
        })


def menuNode():
    return RailwaysBogeyMenuUi.getUiNode(UI_KEY) if _state["registered"] else None


def openMenu(byKey):
    now = time.time()
    if not byKey and now - _state["openedAt"] < _OPEN_DEBOUNCE:
        return
    _state["openedAt"] = now
    if not _state["registered"]:
        RailwaysBogeyMenuUi.registerUI(UI_KEY, UI_DEF)
        _state["registered"] = True
    RailwaysBogeyMenuUi.pushScreen(UI_KEY, {})


def _holdingCasing():
    playerId = clientApi.GetLocalPlayerId()
    item = compFactory.CreateItem(playerId).GetPlayerItem(clientApi.GetMinecraftEnum().ItemPosType.CARRIED, 0) or {}
    return item.get("newItemName") == RAILWAY_CASING


def _onKeyPress(args):
    if str(args.get("key")) == LEFT_ALT and freshPress(_state, args) and _holdingCasing() and not toolboxTakesKey():
        openMenu(True)


def _onMouseWheel(args):
    node = menuNode()
    if node:
        node.scrollBy(-1 if args.get("direction") == 1 else 1)


def _claim(eventName, args):
    if (args.get("itemDict") or {}).get("newItemName") != RAILWAY_CASING or not sneakUseOpens(eventName):
        return False
    openMenu(False)
    return True


def registerBogeyMenuClient(ctx):
    listenClientEvent("OnKeyPressInGame", _onKeyPress)
    listenClientEvent("MouseWheelClientEvent", _onMouseWheel)
    ctx.ext.handsOn.registerUseClaim(_claim)
