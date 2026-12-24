# -*- coding: utf-8 -*-

from ..CreateSDK.ConductorToolboxClient import Lid, lidSound, toolboxLatched, toolboxLidClosing, toolboxOpen
from ..CreateSDK.Ecs import System, registerSystem
from ..QuModLibs.Client import clientApi, levelId
from ..Shared import ConductorToolbox, Conductors
from .EventListen import listenClientEvent

compFactory = clientApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 550
VAR_TOOLBOX = "query.mod.railways_toolbox"
VAR_OPEN = "query.mod.railways_toolbox_open"
IDLE_POLL = 4
_SOUNDS = {"open": toolboxOpen, "closing": toolboxLidClosing, "latched": toolboxLatched}

_tracked = {}
_tick = [0]


def registerConductorToolboxClient(ctx):
    query = compFactory.CreateQueryVariable(levelId)
    query.Register(VAR_TOOLBOX, 0.0)
    query.Register(VAR_OPEN, 0.0)
    listenClientEvent("AddEntityClientEvent", _onAdded)
    listenClientEvent("RemoveEntityClientEvent", _onRemoved)
    for entityId, info in (clientApi.GetEngineActor() or {}).items():
        if (info or {}).get("identifier") == Conductors.CONDUCTOR:
            _track(entityId)
    registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysConductorToolboxClientSystem)


def _track(entityId):
    _tracked[entityId] = {"color": None, "open": None, "lid": Lid()}


def _onAdded(args):
    if args.get("engineTypeStr") == Conductors.CONDUCTOR and args.get("id"):
        _track(args["id"])


def _onRemoved(args):
    _tracked.pop(args.get("id"), None)


def _write(entityId, state, key, var, value):
    if state[key] != value:
        state[key] = value
        compFactory.CreateQueryVariable(entityId).Set(var, float(value))


def update(entityId, state):
    attrs = compFactory.CreateModAttr(entityId)
    color = attrs.GetAttr(ConductorToolbox.ATTR_COLOR, -1)
    color = color if isinstance(color, int) and 0 <= color < len(ConductorToolbox.TOOLBOXES) else -1
    opened = attrs.GetAttr(ConductorToolbox.ATTR_OPEN, 0) if color >= 0 else 0
    opened = opened if isinstance(opened, int) and opened > 0 else 0
    _write(entityId, state, "color", VAR_TOOLBOX, color + 1)
    _write(entityId, state, "open", VAR_OPEN, opened)
    lid = state["lid"]
    if color < 0:
        state["lid"] = Lid()
        return
    sound = lidSound(lid, opened > 0)
    lid.tick(1.0 if opened > 0 else 0.0)
    if sound is not None:
        foot = compFactory.CreatePos(entityId).GetFootPos()
        if foot:
            _SOUNDS[sound](tuple(int(value // 1) for value in foot))


class RailwaysConductorToolboxClientSystem(System):
    requiredComponents = []

    def update(self, dt=0):
        _tick[0] += 1
        for index, (entityId, state) in enumerate(list(_tracked.items())):
            if state["color"] != 0 or (_tick[0] + index) % IDLE_POLL == 0:
                update(entityId, state)
