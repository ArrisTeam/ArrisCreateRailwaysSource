# -*- coding: utf-8 -*-

from ..CreateSDK.StationLimit import addOccupantRule, addToggle

KEY = "railways:train_limit"
LABEL = "限制停靠"
TOOLTIP = ("为即将到站停靠的列车预留空位，", "使列车更均匀地停靠在多个站台")


def registerStationLimit(ctx):
    addToggle(KEY, LABEL, TOOLTIP)
    addOccupantRule(occupant)


def limited(station):
    return bool((getattr(station, "extras", None) or {}).get(KEY))


def occupant(station, presentTrain, train):
    if presentTrain is None or presentTrain is train:
        return station.getNearestTrain() if limited(station) else None
    return presentTrain
