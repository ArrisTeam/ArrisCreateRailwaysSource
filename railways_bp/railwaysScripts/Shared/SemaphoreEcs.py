# -*- coding: utf-8 -*-

from ..CreateSDK.Behaviours import WrenchableBehaviour, WrenchResult
from ..CreateSDK.Ecs import Component, Field
from .Semaphores import SEMAPHORE, wrenched

COMPONENT = "RailwaysSemaphoreComponent"


class RailwaysSemaphoreComponent(Component):
    searchUp = Field(default=False, persistent=True)
    armUp = Field(default=False, synced=True)
    valid = Field(default=False, synced=True)
    distant = Field(default=False, synced=True)
    facing = Field(default="south", synced=True)
    flipped = Field(default=False, synced=True)
    upsideDown = Field(default=False, synced=True)
    spread = Field(default=-1, persistent=True)


class RailwaysSemaphoreWrenchBehaviour(WrenchableBehaviour):

    def onWrenched(self, clickedFace, playerId, **kwargs):
        from ..QuModLibs.Server import levelId, serverApi
        from ..Server.Configs import option

        entity = self._entity
        blockState = serverApi.GetEngineCompFactory().CreateBlockState(levelId)
        states = blockState.GetBlockStates(tuple(int(v) for v in entity.blockPos), entity.dimensionId) or {}
        change = wrenched(states, int(clickedFace), bool(option("simplifiedPlacement")))
        if not change:
            return WrenchResult.HANDLED
        entity._wrenchNewStates = change
        return WrenchResult.PASS_THROUGH


def registerBlocks(ext):
    ext.registerComponent(RailwaysSemaphoreComponent)
    ext.registerBlock(SEMAPHORE, components=[(RailwaysSemaphoreComponent,)],
                      behaviours=[(RailwaysSemaphoreWrenchBehaviour,)])


def replaceMountedTile(ctx):
    if not (ctx.hasCapability("contraption_mounted_visuals") and ctx.hasCapability("contraption_palette_block_poses")):
        return False
    ctx.ext.contraptions.registerPaletteBlockPose([SEMAPHORE], _hiddenTile)
    return True


def _hiddenTile(states):
    return {"hidden": True}
