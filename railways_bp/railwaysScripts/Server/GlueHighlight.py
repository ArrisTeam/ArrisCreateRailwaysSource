# -*- coding: utf-8 -*-

from ..QuModLibs.Server import AllowCall, Call, InjectHttpPlayerId, serverApi

MAX_BLOCKS = 2048
MAX_RANGE = 32.0
RATE = 10
REPLY = "RailwaysGlueGroupReply"
compFactory = serverApi.GetEngineCompFactory()


def registerGlueHighlight(ctx):
    from ..CreateSDK.GlueHighlight import MODE_USE, blockPosOf, positional, rpcEndpoint

    @rpcEndpoint(modes=MODE_USE, rate=RATE, values=lambda pos: blockPosOf(pos) is not None, locate=positional(0),
                 maxRange=MAX_RANGE, channel=(AllowCall, InjectHttpPlayerId))
    def RailwaysGlueGroup(playerId, pos):
        cell = blockPosOf(pos)
        dimensionId = compFactory.CreateDimension(playerId).GetEntityDimensionId()
        Call(playerId, REPLY, groupReply(cell, groupOf(cell, dimensionId)))


def groupOf(cell, dimensionId):
    from ..CreateSDK.GlueHighlight import searchGlueGroup
    return searchGlueGroup(cell, cell, dimensionId, True)


def groupReply(cell, group):
    cluster = None
    if group and len(group) <= MAX_BLOCKS:
        cluster = sorted([int(v) for v in pos] for pos in group)
    return {"pos": [int(v) for v in cell], "cluster": cluster}
