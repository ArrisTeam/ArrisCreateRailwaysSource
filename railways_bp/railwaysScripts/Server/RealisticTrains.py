# -*- coding: utf-8 -*-

from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Handcars import MANAGER, addKind, hasTag
from ..Shared import Handcars
from .Configs import option

TAG = "railways:no_fuel"
FACTOR = 1 / 20.0
SYSTEM_PRIORITY = 549


def registerRealisticTrains(ctx):
    addKind(TAG, speedFactor=FACTOR, turnFactor=FACTOR, accelFactor=FACTOR)
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysRealisticTrainsSystem)


def limited(train, enabled):
    return bool(enabled) and int(getattr(train, "fuelTicks", 0) or 0) <= 0 and not hasTag(train, Handcars.TAG)


def apply(train, enabled):
    want = limited(train, enabled)
    if want == hasTag(train, TAG):
        return False
    if want:
        if train.tags is None:
            train.tags = set()
        train.tags.add(TAG)
    else:
        train.tags.discard(TAG)
    return True


class RailwaysRealisticTrainsSystem(System):
    requiredComponents = []

    def update(self, dt=0):
        enabled = bool(option("realisticTrains"))
        for train in list(MANAGER.trains.values()):
            if enabled or (train.tags and TAG in train.tags):
                apply(train, enabled)
