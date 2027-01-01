# -*- coding: utf-8 -*-

from ..CreateSDK.AnimatedFlywheels import register, registerExternalRule
from ..Shared import AnimatedFlywheels


def registerAnimatedFlywheels(ctx):
    for name in AnimatedFlywheels.BLOCKS:
        registerExternalRule(name, hidden)
    register(list(AnimatedFlywheels.BLOCKS), describe)


def describe(pos, dimensionId):
    return AnimatedFlywheels.parityData(pos)


def hidden(states):
    return {"hidden": True}
