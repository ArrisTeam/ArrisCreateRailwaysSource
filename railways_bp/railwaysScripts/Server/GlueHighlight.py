# -*- coding: utf-8 -*-

import time

from ..QuModLibs.Server import AllowCall, Call, InjectHttpPlayerId, serverApi

MAX_BLOCKS = 2048
MAX_RANGE = 32.0
RATE = 10
REPLY = "RailwaysGlueGroupReply"
FREE_CELLS = 256
CELLS_PER_SECOND = 1024.0
compFactory = serverApi.GetEngineCompFactory()
_recent = {}


def registerGlueHighlight(ctx):
    from ..CreateSDK.GlueHighlight import MODE_USE, blockPosOf, positional, rpcEndpoint

    @rpcEndpoint(modes=MODE_USE, rate=RATE, values=lambda pos: blockPosOf(pos) is not None, locate=positional(0),
                 maxRange=MAX_RANGE, channel=(AllowCall, InjectHttpPlayerId))
    def RailwaysGlueGroup(playerId, pos):
        cell = blockPosOf(pos)
        dimensionId = compFactory.CreateDimension(playerId).GetEntityDimensionId()
        Call(playerId, REPLY, groupReply(cell, groupFor(playerId, cell, dimensionId, time.time())))


def groupOf(cell, dimensionId):
    from ..CreateSDK.GlueHighlight import searchGlueGroup
    return searchGlueGroup(cell, cell, dimensionId, True)


def groupFor(playerId, cell, dimensionId, now):
    for key in [key for key, entry in _recent.items() if entry[2] <= now]:
        del _recent[key]
    entry = _recent.get(playerId)
    if entry is not None:
        return entry[1] if entry[0] == dimensionId and cell in entry[1] else None
    group = groupOf(cell, dimensionId)
    if group and len(group) > FREE_CELLS:
        _recent[playerId] = (dimensionId, group, now + (len(group) - FREE_CELLS) / CELLS_PER_SECOND)
    return group


def groupReply(cell, group):
    cluster = None
    if group and 1 < len(group) <= MAX_BLOCKS:
        cluster = sorted([int(v) for v in pos] for pos in group)
    return {"pos": [int(v) for v in cell], "cluster": cluster}
