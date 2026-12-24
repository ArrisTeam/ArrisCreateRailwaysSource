# -*- coding: utf-8 -*-

import math

from ..CreateSDK.ContraptionWorkbenches import VANILLA_SCREENS
from ..CreateSDK.CustomCarts import registerCustomMinecart
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Minecarts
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
    if _typeOf(entityId) == BENCHCART:
        openWorkbench(playerId, entityId)


def _typeOf(entityId):
    engineType = compFactory.CreateEngineType(entityId)
    return engineType.GetEngineTypeStr() if engineType else None


def openWorkbench(playerId, cartId):
    if not VANILLA_SCREENS:
        compFactory.CreateBlockInfo(playerId).OpenWorkBench()
        return
    from ..CreateSDK.ContraptionScreens import openVanillaScreen

    openVanillaScreen(playerId, Minecarts.WORKBENCH, nearCart(playerId, cartId))


def nearCart(playerId, cartId):
    current = [cartId]

    def stillValid():
        foot = compFactory.CreatePos(playerId).GetFootPos()
        dimensionId = compFactory.CreateDimension(playerId).GetEntityDimensionId()
        if _reaches(foot, dimensionId, current[0]):
            return True
        for other in _cartsAround(foot, dimensionId) if foot else ():
            if _reaches(foot, dimensionId, other):
                current[0] = other
                return True
        return False

    return stillValid


def _reaches(foot, dimensionId, cartId):
    return bool(compFactory.CreateGame(levelId).IsEntityAlive(cartId)) \
        and compFactory.CreateDimension(cartId).GetEntityDimensionId() == dimensionId \
        and Minecarts.withinReach(foot, compFactory.CreatePos(cartId).GetFootPos())


def _cartsAround(foot, dimensionId):
    low = tuple(int(math.floor(v)) - Minecarts.SEARCH_REACH for v in foot)
    high = tuple(int(math.ceil(v)) + Minecarts.SEARCH_REACH for v in foot)
    found = compFactory.CreateGame(levelId).GetEntitiesInSquareArea(None, low, high, dimensionId) or ()
    return [entityId for entityId in found if _typeOf(entityId) == BENCHCART]
