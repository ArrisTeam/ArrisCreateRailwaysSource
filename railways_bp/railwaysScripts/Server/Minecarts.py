# -*- coding: utf-8 -*-

from ..CreateSDK.CustomCarts import registerCustomMinecart
from ..QuModLibs.Server import serverApi
from ..Shared.Minecarts import BENCHCART
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()


def registerMinecarts(ctx):
    registerCustomMinecart(BENCHCART, BENCHCART)
    listenServerEvent("PlayerDoInteractServerEvent", _onInteract)


def _onInteract(args):
    entityId = args.get("interactEntityId")
    playerId = args.get("playerId")
    if not entityId or not playerId:
        return
    engineType = compFactory.CreateEngineType(entityId)
    if not engineType or engineType.GetEngineTypeStr() != BENCHCART:
        return
    compFactory.CreateBlockInfo(playerId).OpenWorkBench()
