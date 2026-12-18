# -*- coding: utf-8 -*-

CONDITION_ID = "railways:loaded"
TITLE = "区块加载"
WAITING = "等待区块加载"


def stationLoaded(data, context, train):
    station = train.getCurrentStation()
    if station is None or not station.blockEntityPos:
        return False
    return bool(train.env.isActiveChunk(station.blockEntityDimension, station.blockEntityPos))


def waitingStatus(data, context, train):
    return WAITING


def spec():
    return {"title": TITLE, "icon": None, "defaultData": {}, "tickCompletion": stationLoaded,
            "waitingStatus": waitingStatus}


def registerConditions(ctx):
    result = ctx.ext.trains.registerScheduleCondition(CONDITION_ID, spec())
    if not result.get("ok"):
        raise RuntimeError("registerScheduleCondition %s: %s" % (CONDITION_ID, result.get("error")))
