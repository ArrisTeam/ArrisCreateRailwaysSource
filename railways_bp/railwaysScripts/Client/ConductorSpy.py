# -*- coding: utf-8 -*-

from ..CreateSDK.ConductorSpyClient import UseKeyEdge, onHold, onPress, onTapRelease
from ..CreateSDK.Ecs import System, registerSystem
from ..QuModLibs.Client import AllowCall, Call, clientApi, levelId
from ..QuModLibs.UI import ScreenNodeWrapper
from ..Shared import ClientSettings, ConductorSpy
from . import Settings
from .EventListen import listenClientEvent

compFactory = clientApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 549
KEEPALIVE_TICKS = 10
FIRST_PERSON = 2
_WALK_SNEAK = clientApi.GetMinecraftEnum().WalkState.Sneak
OVERLAY_KEY = "spy_overlay"
OVERLAY_DEF = "railwaysSpyOverlay.main"
_state = {"conductor": None, "pressed": set(), "sent": None, "sentAt": 0, "tick": 0, "locked": False, "overlay": False,
          "registered": False}
_edge = UseKeyEdge()


def registerConductorSpyClient(ctx):
    listenClientEvent("OnKeyPressInGame", _onKeyPress)
    listenClientEvent("RightClickBeforeClientEvent", _onRightClick)
    listenClientEvent("HoldBeforeClientEvent", _onHold)
    listenClientEvent("TapOrHoldReleaseClientEvent", _onTapRelease)
    listenClientEvent("RightClickReleaseClientEvent", _onRightClickRelease)
    listenClientEvent("LeftClickBeforeClientEvent", _onLeftClick)
    listenClientEvent("TapBeforeClientEvent", _onTap)
    listenClientEvent("ClientJumpButtonPressDownEvent", _onJumpButtonDown)
    listenClientEvent("ClientJumpButtonReleaseEvent", _onJumpButtonUp)
    registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysConductorSpyClientSystem)


@AllowCall
def RailwaysSpyStart(conductorId):
    start(str(conductorId))


@AllowCall
def RailwaysSpyStop():
    end(notify=False)


def possessing():
    return _state["conductor"]


def start(conductorId):
    if _state["conductor"] is not None and _state["conductor"] != conductorId:
        compFactory.CreateCamera(levelId).ResetCameraBindActorId()
    if not compFactory.CreateCamera(levelId).SetCameraBindActorId(conductorId):
        _state["conductor"] = None
        _lock(False)
        Call("RailwaysSpyStop")
        return False
    _state.update(conductor=conductorId, pressed=set(), sent=None, sentAt=_state["tick"])
    _edge.forget()
    _lock(True)
    return True


def end(notify=True):
    if _state["conductor"] is None:
        _lock(False)
        return
    _state["conductor"] = None
    _state["pressed"] = set()
    _edge.forget()
    compFactory.CreateCamera(levelId).ResetCameraBindActorId()
    _lock(False)
    if notify:
        Call("RailwaysSpyStop")


def _lock(locked):
    if _state["locked"] == locked:
        return
    _state["locked"] = locked
    motion = compFactory.CreateActorMotion(clientApi.GetLocalPlayerId())
    if locked:
        motion.LockInputVector((0.0, 0.0))
    else:
        motion.UnlockInputVector()
    operation = compFactory.CreateOperation(levelId)
    operation.SetCanJump(not locked)
    operation.SetCanInair(not locked)
    clientApi.HideExpGui(locked)
    compFactory.CreateActorRender(clientApi.GetLocalPlayerId()).SetPlayerItemInHandVisible(not locked, FIRST_PERSON)
    _showOverlay(locked and Settings.isEnabled(ClientSettings.SPY_SCANLINES))


class RailwaysSpyOverlayUi(ScreenNodeWrapper):
    pass


def _showOverlay(show):
    if _state["overlay"] == show:
        return
    if show:
        if not _state["registered"]:
            RailwaysSpyOverlayUi.registerUI(OVERLAY_KEY, OVERLAY_DEF)
            _state["registered"] = True
        if not RailwaysSpyOverlayUi.createUI(OVERLAY_KEY, isHud=1):
            return
    else:
        RailwaysSpyOverlayUi.removeClsUI(OVERLAY_KEY)
    _state["overlay"] = show


class RailwaysConductorSpyClientSystem(System):
    requiredComponents = []

    def update(self, dt=0):
        _state["tick"] += 1
        conductorId = _state["conductor"]
        if conductorId is None:
            if _state["locked"]:
                _lock(False)
            return
        if not compFactory.CreateEngineType(conductorId).GetEngineTypeStr():
            end()
            return
        if clientApi.GetWalkState() == _WALK_SNEAK:
            end()
            return
        _showOverlay(Settings.isEnabled(ClientSettings.SPY_SCANLINES))
        _sendInput()


def _sendInput():
    playerId = clientApi.GetLocalPlayerId()
    rot = compFactory.CreateRot(playerId).GetRot() or (0.0, 0.0)
    stick = compFactory.CreateActorMotion(playerId).GetInputVector() or (0.0, 0.0)
    mask = ConductorSpy.keyMask(_state["pressed"])
    pitch, yaw = float(rot[0]), float(rot[1])
    left, forward = round(float(stick[0]), 2), round(float(stick[1]), 2)
    payload = (mask, round(pitch, 1), round(yaw, 1), left, forward)
    if payload == _state["sent"] and _state["tick"] - _state["sentAt"] < KEEPALIVE_TICKS:
        return
    _state["sent"] = payload
    _state["sentAt"] = _state["tick"]
    Call("RailwaysSpyInput", mask, pitch, yaw, left, forward)


def _onKeyPress(args):
    if _state["conductor"] is None:
        return
    args = args or {}
    try:
        code = int(str(args.get("key")))
    except (TypeError, ValueError):
        return
    key = ConductorSpy.KEYCODES.get(code)
    if key is None:
        return
    if str(args.get("isDown")) == "1":
        _state["pressed"].add(key)
    else:
        _state["pressed"].discard(key)


def _onJumpButtonDown(args):
    if _state["conductor"] is not None:
        _state["pressed"].add(ConductorSpy.JUMP)


def _onJumpButtonUp(args):
    _state["pressed"].discard(ConductorSpy.JUMP)


def _tryInteract(args):
    if _state["conductor"] is None:
        return False
    if "cancel" in args:
        args["cancel"] = True
    Call("RailwaysSpyInteract")
    return True


def _onRightClick(args):
    return onPress(_edge, args, _tryInteract)


def _onHold(args):
    return onHold(_edge, args, _tryInteract)


def _onTapRelease(args):
    return onTapRelease(_edge, args, _tryInteract)


def _onRightClickRelease(args):
    _edge.release()


def _cancelWhilePossessing(args):
    if _state["conductor"] is not None and args is not None and "cancel" in args:
        args["cancel"] = True


def _onLeftClick(args):
    _cancelWhilePossessing(args)


def _onTap(args):
    _cancelWhilePossessing(args)
