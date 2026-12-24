# -*- coding: utf-8 -*-

from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Advancements, PaintPitchers, Repainting
from ..Shared.Paint import PAINT
from .Advancements import award
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()
_OFFHAND = 1


def registerPitchers(ctx):
    PaintPitchers.registerTanks(ctx)
    compFactory.CreateItem(levelId).GetUserDataInEvent("PlayerEatFoodServerEvent")
    listenServerEvent("PlayerEatFoodServerEvent", _onDrink)
    listenServerEvent("ServerItemTryUseEvent", _onTryUse)


def _onTryUse(args):
    offhand = compFactory.CreateItem(args.get("playerId")).GetPlayerItem(_OFFHAND, 0)
    if Repainting.blocksDrinking(args.get("itemDict"), offhand):
        args["cancel"] = True


def _onDrink(args):
    item = args.get("itemDict") or {}
    fluid = PaintPitchers.fluidOf(item.get("newItemName"))
    if fluid is None or fluid[0] != PAINT:
        return
    seconds = PaintPitchers.levelsOf(item)
    compFactory.CreateEffect(args.get("playerId")).AddEffectToEntity("poison", seconds, 0, True)
    award(args.get("playerId"), Advancements.STRANGE_TEA)
