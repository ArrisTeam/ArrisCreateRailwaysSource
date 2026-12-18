# -*- coding: utf-8 -*-

from ..CreateSDK.SwitchHints import MANAGER, MODE_ANY, rpcEndpoint
from ..QuModLibs.Server import AllowCall, Call, InjectHttpPlayerId, serverApi
from ..Shared import SwitchHints, Switches

RATE = 4
compFactory = serverApi.GetEngineCompFactory()


def registerSwitchHints(ctx):
    @rpcEndpoint(modes=MODE_ANY, rate=RATE, values=lambda hints: isinstance(hints, bool),
                 channel=(AllowCall, InjectHttpPlayerId))
    def RailwaysSwitchHints(playerId, hints):
        pos = compFactory.CreatePos(playerId).GetFootPos()
        dimensionId = compFactory.CreateDimension(playerId).GetEntityDimensionId()
        if pos is None:
            return
        boxes, lines = collect(list(MANAGER.graphs.values()), tuple(pos), dimensionId, hints)
        Call(playerId, SwitchHints.REPLY, SwitchHints.reply(boxes, lines))


def _distSq(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def _near(location, pos, dimensionId):
    if location is None or location.dimension != dimensionId:
        return False
    return _distSq(location.getLocation(), pos) <= SwitchHints.RANGE ** 2


def collect(graphs, pos, dimensionId, hints):
    boxes, lines = [], []
    for graph in graphs:
        if hints:
            color = SwitchHints.graphColor(graph.id)
            for location, node in list(graph.nodes.items()):
                if not _near(location, pos, dimensionId):
                    continue
                connections = graph.getConnectionsFrom(node) or {}
                box = SwitchHints.junctionBox(location.getLocation(),
                                              [other.location.getLocation() for other in connections])
                if box is not None:
                    boxes.append((box[0], box[1], color))
        for switch in graph.getPoints(Switches.POINT_TYPE) or ():
            point = getattr(switch, "switchPoint", None)
            if not getattr(switch, "byState", None) or not _near(point, pos, dimensionId):
                continue
            active = switch.byState.get(switch.state)
            lines.extend(SwitchHints.exitLines(point.getLocation(), [exit_.getLocation() for exit_ in switch.byState.values()],
                                               active.getLocation() if active is not None else None))
    boxes.sort(key=lambda box: _distSq([(box[0][i] + box[1][i]) / 2.0 for i in range(3)], pos))
    lines.sort(key=lambda line: _distSq(line[0], pos))
    return boxes, lines
