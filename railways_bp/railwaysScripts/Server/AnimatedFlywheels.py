# -*- coding: utf-8 -*-

from ..CreateSDK.AnimatedFlywheels import register, registerExternalRule
from ..Shared import AnimatedFlywheels


def registerAnimatedFlywheels(ctx):
    for name in AnimatedFlywheels.BLOCKS:
        registerExternalRule(name, hidden)
    register(list(AnimatedFlywheels.BLOCKS), None)


def hidden(states):
    return {"hidden": True}
