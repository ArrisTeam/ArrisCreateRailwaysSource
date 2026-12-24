# -*- coding: utf-8 -*-

from ..CreateSDK.BoilersClient import (assistRange, clickPick, getBlockStatesFromAux, holdsSingle, isReplaceableName, mayBuild,
                                       offhandItemName, registerItemUseOnInterceptor)
from ..CreateSDK.ClientInteractions import isShifting
from ..CreateSDK.Ecs import System, registerSystem
from ..QuModLibs.Client import clientApi, levelId
from ..Shared import Boilers
from .EventListen import listenClientEvent

compFactory = clientApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 554
PREVIEW_KEY = "railways:boiler_target"
PREVIEW_COLOR = (1.0, 1.0, 1.0)
MAX_DISTANCE_SQR = 64.0
_ext = [None]
_held = [None]


def registerBoilersClient(ctx):
    listenClientEvent("OnCarriedNewItemChangedClientEvent", _onCarriedChanged)
    registerItemUseOnInterceptor(_claims)
    if ctx.hasCapability("outline"):
        _ext[0] = ctx.ext
        registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysBoilerPreview)


def _onCarriedChanged(args):
    _held[0] = (args.get("itemDict") or {}).get("newItemName") or ""


def _heldName():
    if _held[0] is None:
        item = compFactory.CreateItem(clientApi.GetLocalPlayerId()).GetCarriedItem() or {}
        _held[0] = item.get("newItemName") or ""
    return _held[0]


def _statesAt(pos):
    name, aux = compFactory.CreateBlockInfo(levelId).GetBlock(pos) or ("", 0)
    return name, (getBlockStatesFromAux(name, aux) or {}) if Boilers.isBoiler(name) else {}


def targetFrom(pos, clickPos):
    _name, states = _statesAt(pos)
    axis = states.get(Boilers.STATE_AXIS)
    if axis not in Boilers.AXES:
        return None
    at = Boilers.helperTarget(pos, axis, clickPos, assistRange(holdsSingle(_heldName(), offhandItemName())),
                              lambda cell: _statesAt(cell)[1].get(Boilers.STATE_AXIS) == axis,
                              lambda cell: isReplaceableName(_statesAt(cell)[0]))
    return None if at is None else (at, Boilers.helperStates(states))


def _mayAssist():
    return Boilers.isBoiler(_heldName()) and not isShifting() and mayBuild(clientApi, clientApi.GetLocalPlayerId())


def _claims(args):
    if not Boilers.isBoiler(args.get("blockName")) or not _mayAssist():
        return False
    pos = (int(args["x"]), int(args["y"]), int(args["z"]))
    return targetFrom(pos, (args.get("clickX", 0.5), args.get("clickY", 0.5), args.get("clickZ", 0.5))) is not None


class RailwaysBoilerPreview(System):
    requiredComponents = []

    def update(self, dt=0):
        if not _mayAssist():
            return
        pick = clickPick()
        if pick.get("type") != "Block":
            return
        pos = (int(pick["x"]), int(pick["y"]), int(pick["z"]))
        foot = compFactory.CreatePos(clientApi.GetLocalPlayerId()).GetFootPos()
        if foot and sum((pos[i] + 0.5 - foot[i]) ** 2 for i in range(3)) > MAX_DISTANCE_SQR:
            return
        hit = [pick.get(key, pos[i] + 0.5) - pos[i] for i, key in enumerate(("hitPosX", "hitPosY", "hitPosZ"))]
        found = targetFrom(pos, hit)
        if found is not None:
            low, high = Boilers.outlineBox(*found)
            _ext[0].outline.showAabb(PREVIEW_KEY, low, high, PREVIEW_COLOR)
