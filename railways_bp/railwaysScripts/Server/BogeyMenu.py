# -*- coding: utf-8 -*-

from ..QuModLibs.Server import AllowCall, InjectHttpPlayerId
from ..Shared import Bogeys


def registerBogeyMenu(ctx):
    from ..CreateSDK.TrainServer import MODE_USE, oneOf, rpcEndpoint, select

    styles = Bogeys.menuStyles()

    @rpcEndpoint(modes=MODE_USE, values=lambda style: oneOf(style, styles), channel=(AllowCall, InjectHttpPlayerId))
    def RailwaysSelectBogeyStyle(playerId, style):
        select(playerId, str(style))
