# -*- coding: utf-8 -*-

from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Handcars import hasTag
from ..CreateSDK.TrainRelocation import MANAGER, UNLIMITED_RANGE_RULES, sessionTrainId, tryToParkNearby
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Handcars
from .Configs import option

PARK_DISTANCE = 1.25
_CREATIVE = 1
SYSTEM_PRIORITY = 548
_watching = {}


def registerTrainRelocation(ctx):
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysTrainRelocationSystem)
    if unlimitedCreative not in UNLIMITED_RANGE_RULES:
        UNLIMITED_RANGE_RULES.append(unlimitedCreative)


def unlimitedCreative(playerId, train):
    if not option("unlimitedCreativeRelocation"):
        return False
    return serverApi.GetEngineCompFactory().CreateGame(levelId).GetPlayerGameType(playerId) == _CREATIVE


def leadPosition(train):
    if train is None or not train.carriages:
        return None
    point = train.carriages[0].getLeadingPoint()
    position = point.getPosition(train.graph) if point is not None else None
    return tuple(round(float(v), 4) for v in position) if position is not None else None


def relocated(train, before):
    if train is None or getattr(train, "invalid", False) or abs(float(train.speed or 0.0)) > 1e-6:
        return False
    after = leadPosition(train)
    return before is not None and after is not None and after != before and not hasTag(train, Handcars.TAG)


def step(players, sessionOf, trainOf, park):
    current = {}
    for playerId in players:
        trainId = sessionOf(playerId)
        if trainId is not None:
            current[playerId] = trainId
    parked = []
    for playerId in list(_watching):
        trainId, before = _watching[playerId]
        if current.get(playerId) == trainId:
            continue
        _watching.pop(playerId)
        train = trainOf(trainId)
        if relocated(train, before):
            park(train, PARK_DISTANCE)
            parked.append(trainId)
    for playerId, trainId in current.items():
        _watching[playerId] = (trainId, leadPosition(trainOf(trainId)))
    return parked


class RailwaysTrainRelocationSystem(System):
    requiredComponents = []

    def update(self, dt=0):
        players = serverApi.GetPlayerList() or []
        if not players and not _watching:
            return
        step(players, sessionTrainId, MANAGER.trains.get, tryToParkNearby)
