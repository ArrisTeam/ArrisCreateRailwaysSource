# -*- coding: utf-8 -*-

import weakref

from ..CreateSDK.SwitchApproach import CONTROL_HOOKS, STEER_LEFT, STEER_RIGHT, setSkipSwitches
from ..QuModLibs.Server import Call
from ..Shared import SwitchHud, Switches
from .Configs import option

_watches = weakref.WeakKeyDictionary()


class _Watch(object):

    def __init__(self):
        self.cooldown = 0
        self.side = None
        self.found = None
        self.sent = None


def registerSwitchApproach(ctx):
    if onControl not in CONTROL_HOOKS:
        CONTROL_HOOKS.append(onControl)


def steerOf(manualSteer):
    if manualSteer == STEER_LEFT:
        return -1
    if manualSteer == STEER_RIGHT:
        return 1
    return 0


def arrivalState(switch, reachedVia, edge, graph):
    seen = set()
    while edge is not None and edge not in seen:
        seen.add(edge)
        via = reachedVia.get(edge)
        if via is None:
            return None
        node1, node2 = via[1]
        for node in (node1, node2):
            state = switch.stateAt(node.location)
            if state is not None:
                return state
        edge = graph.getConnection(node1, node2)
    return None


def findApproachableSwitch(train, forward):
    graph = train.graph
    if graph is None:
        return None
    found = []

    def pointTest(distance, reachedVia, current, point):
        if getattr(point, "typeName", None) != Switches.POINT_TYPE:
            return False
        (node1, node2), edge = current
        headOn = point.isPrimary(node2)
        found.append((point, headOn, None if headOn else arrivalState(point, reachedVia, edge, graph)))
        return True

    previous = setSkipSwitches(True)
    try:
        train.navigation.searchPoints(SwitchHud.searchDistance(train.speed, train.acceleration()), forward, pointTest)
    finally:
        setSkipSwitches(previous)
    return found[0] if found else None


def onControl(session, train, forwardSide, spaceDown):
    watch = _watches.get(session)
    if watch is None:
        watch = _watches[session] = _Watch()
    watch.cooldown -= 1
    if spaceDown or watch.cooldown <= 0 or watch.side != forwardSide:
        watch.found = findApproachableSwitch(train, forwardSide)
        watch.side = forwardSide
        watch.cooldown = SwitchHud.SEARCH_COOLDOWN
    if watch.found is None:
        _send(session, watch, SwitchHud.CLEAR)
        return
    switch, headOn, arrival = watch.found
    steerState = Switches.fromSteer(steerOf(train.manualSteer), forwardSide)
    if spaceDown and switch.automatic and not switch.locked and not train.navigation.isActive() \
            and option("flipDistantSwitches"):
        target = SwitchHud.wanted(headOn, steerState, arrival)
        if target is not None:
            switch.trySetSwitchState(target)
    wrong = SwitchHud.isWrong(switch.state, headOn, steerState, arrival)
    _send(session, watch, SwitchHud.payload(switch.state, switch.automatic, wrong, switch.locked))


def _send(session, watch, data):
    if data == watch.sent or (watch.sent is None and data == SwitchHud.CLEAR):
        watch.sent = data
        return
    watch.sent = data
    if not session.remote and session.playerId is not None:
        Call(session.playerId, SwitchHud.EVENT, data)
