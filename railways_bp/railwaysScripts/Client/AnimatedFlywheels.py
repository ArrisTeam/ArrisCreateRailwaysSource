# -*- coding: utf-8 -*-

from ..CreateSDK.AnimatedFlywheelsClient import Cell, Pose, WHOLE_SHAFT, _renderState, register, registerExternalRule
from ..QuModLibs.Client import clientApi
from ..Shared import AnimatedFlywheels, ClientSettings
from . import Settings

compFactory = clientApi.GetEngineCompFactory()
MAX_STEP = 4.0


def registerAnimatedFlywheelsClient(ctx):
    for name in AnimatedFlywheels.BLOCKS:
        registerExternalRule(name, hidden)
    register(list(AnimatedFlywheels.BLOCKS), provider, onFrame=onFrame)


def hidden(states):
    return {"hidden": True}


def shaftAngle(view):
    parity = (view.data or {}).get(AnimatedFlywheels.PARITY)
    if not parity or not WHOLE_SHAFT:
        return 0.0
    pose = WHOLE_SHAFT(Pose(euler=AnimatedFlywheels.blockEuler(view.states)), Cell(None, tuple(parity)))
    return float(pose.childEuler[1]) if pose.childEuler else 0.0


def provider(view):
    core = AnimatedFlywheels.coreEuler(view.states)
    return [{"entityType": AnimatedFlywheels.MOUNTED_ENTITY, "core": core,
             "molang": {AnimatedFlywheels.TEX_VAR: float(AnimatedFlywheels.textureIndex(view.blockName)),
                        AnimatedFlywheels.ANGLE_VAR: 0.0, AnimatedFlywheels.SHAFT_VAR: shaftAngle(view)}}]


def onFrame(view, frame):
    state = _renderState.get(view.contraptionId)
    if not state or state.get("kind") != AnimatedFlywheels.CARRIAGE_KIND:
        return
    forward = state.get("carriageForward")
    direction = AnimatedFlywheels.directionOf(forward)
    if not AnimatedFlywheels.animated(view.states, direction):
        return
    data = view.temporaryData
    center = tuple(frame.center)
    last = data.get("center")
    data["center"] = center
    if last is None or not Settings.isEnabled(ClientSettings.ANIMATED_FLYWHEELS):
        return
    distance = AnimatedFlywheels.travelled(last, center, frame.quat, forward)
    if not distance or abs(distance) > MAX_STEP:
        return
    angle = (data.get("angle", 0.0) + AnimatedFlywheels.angleStep(distance, direction)) % 360.0
    data["angle"] = angle
    for entityId in frame.entityIds:
        query = compFactory.CreateQueryVariable(entityId)
        if query:
            query.Set(AnimatedFlywheels.ANGLE_VAR, angle)
