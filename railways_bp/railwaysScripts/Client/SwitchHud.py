# -*- coding: utf-8 -*-

from ..CreateSDK.SwitchHudClient import instance as trainHud
from ..QuModLibs.Client import AllowCall
from ..Shared import SwitchHud

_current = {"hud": None, "data": None, "automatic": False, "progress": 0.0, "ticking": None}


def registerSwitchHudClient(ctx):
    if _tick not in trainHud.tickHooks:
        trainHud.tickHooks.append(_tick)
    if overlaySprites not in trainHud.overlays:
        trainHud.overlays.append(overlaySprites)


@AllowCall
def RailwaysSwitchHud(data):
    receive(trainHud.state, data)


def receive(hud, data):
    data = SwitchHud.parse(data)
    _current["hud"] = hud
    _current["data"] = data
    if data is not None:
        _current["automatic"] = data["a"]


def _shown(hud):
    return _current["data"] if hud is not None and _current["hud"] is hud else None


def _tick():
    tick(trainHud.state)


def tick(hud):
    if _current["ticking"] is not hud:
        _current["ticking"] = hud
        _current["progress"] = 0.0
    _current["progress"] = SwitchHud.chase(_current["progress"], _shown(hud) is not None)


def overlaySprites(hud):
    if _current["ticking"] is not hud:
        return []
    return SwitchHud.sprites(_shown(hud), _current["automatic"], _current["progress"])
