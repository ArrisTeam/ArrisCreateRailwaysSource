# -*- coding: utf-8 -*-

from ..CreateSDK.CustomCarts import registerCustomMinecart
from ..Shared.Minecarts import BENCHCART


def registerMinecartsClient(ctx):
    registerCustomMinecart(BENCHCART, BENCHCART)
