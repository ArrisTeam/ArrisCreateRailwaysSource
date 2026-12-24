# -*- coding: utf-8 -*-

import time

from ..CreateSDK.Ecs import System, registerSystem
from ..QuModLibs.Client import AllowCall, Call, clientApi
from ..Shared import Semaphores
from ..Shared.SemaphoreEcs import COMPONENT, registerBlocks, replaceMountedTile

SYSTEM_PRIORITY = 545
MOUNTED = Semaphores.NAMESPACE + ":semaphore_mounted"
CHECK_FRAMES = 10
ASK_SECONDS = 5.0
_simplified = {"value": True, "asked": None}


def registerSemaphoresClient(ctx):
    registerBlocks(ctx.ext)
    _registerSystem()
    if replaceMountedTile(ctx):
        ctx.ext.contraptions.registerMountedVisual(Semaphores.SEMAPHORE, mountedProvider)


def simplifiedPlacement():
    now = time.time()
    if _simplified["asked"] is None or now - _simplified["asked"] > ASK_SECONDS:
        _simplified["asked"] = now
        Call("RailwaysSemaphoreRules")
    return _simplified["value"]


@AllowCall
def RailwaysSemaphoreRulesReply(simplified):
    _simplified["value"] = bool(simplified)


def mountedProvider(view):
    states = view.states or {}
    yaw = Semaphores.facingBoneYaw(str(states.get(Semaphores.STATE_FACING, "south")))
    flipped = 1.0 if states.get(Semaphores.STATE_FLIPPED) else 0.0
    upsideDown = 1.0 if states.get(Semaphores.STATE_UPSIDE_DOWN) else 0.0
    return [{"entityType": MOUNTED, "core": (0.0, yaw, 0.0),
             "molang": {"query.mod.sem_flipped": flipped, "query.mod.sem_upside_down": upsideDown}}]


def wanted(comp):
    return (
        ("variable.arm_target", 1.0 if comp.armUp else 0.0),
        ("variable.yellow", 1.0 if comp.distant else 0.0),
        ("variable.valid", 1.0 if comp.valid else 0.0),
        ("variable.flipped", 1.0 if comp.flipped else 0.0),
        ("variable.upside_down", 1.0 if comp.upsideDown else 0.0),
        ("variable.facing_ry", Semaphores.facingBoneYaw(str(comp.facing))),
        ("variable.set", 1.0),
    )


def push(info, pos, values, previous):
    current = info.GetBlockEntityMolangValue(pos, "variable.set")
    if current is None:
        return False
    if float(current) != 1.0:
        previous = None
    for index, (name, value) in enumerate(values):
        if previous is None or previous[index][1] != value:
            info.SetBlockEntityMolangValue(pos, name, value)
    return True


def _registerSystem():
    @registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)
    class RailwaysSemaphoreVisualSystem(System):
        requiredComponents = [COMPONENT]

        def __init__(self, world):
            super(RailwaysSemaphoreVisualSystem, self).__init__(world)
            self._written = {}
            self._frame = 0

        def onEntityRemoved(self, entity):
            self._written.pop(entity.id, None)
            super(RailwaysSemaphoreVisualSystem, self).onEntityRemoved(entity)

        def onEntitySilentRemoved(self, entity):
            self._written.pop(entity.id, None)
            super(RailwaysSemaphoreVisualSystem, self).onEntitySilentRemoved(entity)

        def onDimensionChanged(self, toDimensionId):
            self._written = {}

        def update(self, dt=0):
            self._frame += 1
            check = self._frame % CHECK_FRAMES == 0
            info = None
            for entity in list(self._matchedEntities):
                comp = entity.getComponent(COMPONENT)
                if comp is None or not entity.active or entity.blockPos is None:
                    continue
                values = wanted(comp)
                previous = self._written.get(entity.id)
                if previous == values and not check:
                    continue
                if info is None:
                    info = clientApi.GetEngineCompFactory().CreateBlockInfo(clientApi.GetLevelId())
                if push(info, tuple(int(v) for v in entity.blockPos), values, previous):
                    self._written[entity.id] = values
                else:
                    self._written.pop(entity.id, None)
