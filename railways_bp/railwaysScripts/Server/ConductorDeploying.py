# -*- coding: utf-8 -*-

from ..CreateSDK.ConductorDeploying import register
from ..Shared import Conductors, ConductorSpy, RemoteControl, Whistles
from .Configs import option
from .Conductors import applyItem, jobOf, setJob, trackedConductors
from .ConductorSpy import boundLens
from .ConductorToolbox import carrying, equip
from .RemoteControl import copyFrequencies
from .Whistles import boundWhistle, ringBell, takeHeldSchedules, trainRidden

_ONE = "one"


def registerConductorDeploying(ctx):
    result = register(Conductors.CONDUCTOR, onDeployerUse)
    if not result.get("ok"):
        raise RuntimeError("DeployerEntityHandlers.register failed: %s" % result.get("error"))


def onDeployerUse(ctx):
    entityId, held = ctx["entityId"], ctx["heldItem"]
    if entityId not in trackedConductors():
        return None
    used = _use(entityId, held)
    if used == _ONE:
        left = int(held.get("count", 1) or 1) - 1
        return {"heldAfter": dict(held, count=left) if left > 0 else None}
    return used


def _use(entityId, held):
    name = held.get("newItemName")
    if applyItem(entityId, name):
        return _ONE
    if name == Conductors.ANDESITE_CASING:
        return None
    if carrying(entityId):
        return {}
    if not name:
        schedules = takeHeldSchedules(entityId)
        return {"heldAfter": schedules[0], "drops": schedules[1:]} if schedules else None
    job = jobOf(entityId)
    if job == Conductors.JOB_REDSTONE_OPERATOR:
        if name == RemoteControl.LINK_ITEM:
            setJob(entityId, Conductors.JOB_REMOTE_CONTROL)
            return _ONE
        if name == ConductorSpy.GOGGLES:
            setJob(entityId, Conductors.JOB_SPY)
            return _ONE
        if equip(entityId, held):
            return _ONE
    elif job == Conductors.JOB_REMOTE_CONTROL and name == RemoteControl.CONTROLLER_ITEM:
        copyFrequencies(entityId, held)
        return {}
    return _bind(entityId, job, held)


def _bind(entityId, job, held):
    name = held.get("newItemName")
    if name == ConductorSpy.LENS and job == Conductors.JOB_SPY:
        return {"heldAfter": boundLens(held, entityId)}
    train = trainRidden(entityId) if name == Whistles.ITEM and not option("mustOwnBoundTrain") else None
    if train is None:
        return None
    ringBell(entityId)
    return {"heldAfter": boundWhistle(held, train, entityId)}
