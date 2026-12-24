# -*- coding: utf-8 -*-

from ..CreateSDK.ServerInteractions import CONSUMED_NO_SWING, swingPlayerHand

NO_SWING = CONSUMED_NO_SWING or True


def swing(playerId):
    if swingPlayerHand:
        swingPlayerHand(playerId)
