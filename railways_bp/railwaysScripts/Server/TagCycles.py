# -*- coding: utf-8 -*-

from ..QuModLibs.Server import AllowCall, InjectHttpPlayerId, serverApi
from ..Shared import TagCycles

compFactory = serverApi.GetEngineCompFactory()
_CARRIED, _OFFHAND = 2, 1


def registerTagCycles(ctx):
    from ..CreateSDK.TrainServer import MODE_USE, oneOf, rpcEndpoint

    @rpcEndpoint(modes=MODE_USE, values=lambda target: oneOf(target, TagCycles.ITEMS), channel=(AllowCall, InjectHttpPlayerId))
    def RailwaysSelectCycleItem(playerId, target):
        select(playerId, str(target))


def _hands():
    enum = serverApi.GetMinecraftEnum().ItemPosType
    return getattr(enum, "CARRIED", _CARRIED), getattr(enum, "OFFHAND", _OFFHAND)


def select(playerId, target):
    itemComp = compFactory.CreateItem(playerId)
    carried, offhand = _hands()
    for posType in (carried, offhand):
        item = itemComp.GetPlayerItem(posType, 0, True) or {}
        name = item.get("newItemName")
        if not TagCycles.canSwap(name, target):
            continue
        if name != target:
            if posType == carried:
                itemComp.SpawnItemToPlayerCarried(TagCycles.swapped(item, target), playerId)
            else:
                itemComp.SetPlayerAllItems({(offhand, 0): TagCycles.swapped(item, target)})
        return True
    return False
