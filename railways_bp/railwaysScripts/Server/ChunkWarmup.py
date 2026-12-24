# -*- coding: utf-8 -*-

from ..CreateSDK.ChunkWarmup import later, pending
from ..CreateSDK.ServerRedstone import throughReceiver, turnedOffBeside
from .NeighborSignal import OFFSETS, neighbor, strengthAt, switched

CONFIRM_TICKS = 4
WAIT_TICKS = 20
PULSE_TICKS = 2
_AROUND = (2, 3, 4, 5)
_passed = set()
_written = {}
_blinks = {}


def clear():
    for table in (_passed, _written, _blinks):
        table.clear()


def dark(pos, dimensionId, side):
    return bool(pending) and pending(neighbor(pos, side), dimensionId)


def certain(args):
    pos, dimensionId = (args["posX"], args["posY"], args["posZ"]), args["dimensionId"]
    return switched(args) and strengthAt(pos, dimensionId) >= 0 and not _anyDark(pos, dimensionId)


def _anyDark(pos, dimensionId):
    return any(dark(pos, dimensionId, side) for side in _AROUND)


def followed(pos, dimensionId):
    if later:
        _passed.add((dimensionId, pos))
        later(PULSE_TICKS, _forgetPassed, pos, dimensionId)


def _forgetPassed(pos, dimensionId):
    _passed.discard((dimensionId, pos))


def wrote(pos, dimensionId):
    def forget(_pos, _dimensionId):
        if _written.get((dimensionId, pos)) is forget:
            del _written[(dimensionId, pos)]

    if later:
        _written[(dimensionId, pos)] = forget
        later(CONFIRM_TICKS, forget, pos, dimensionId)


def unseen(cells, dimensionId, refresh, settle):
    if not throughReceiver or _dawning(cells[0], dimensionId, settle):
        return
    if any((dimensionId, cell) in _passed for cell in cells) or throughReceiver(list(cells), dimensionId):
        return
    refresh(cells[0], dimensionId, powered=True)
    if any(turnedOffBeside(neighbor(cell, side), dimensionId) for cell in cells for side in range(len(OFFSETS))):
        later(PULSE_TICKS, settle, cells[0], dimensionId)


def blinked(cells, dimensionId, refresh, settle):
    if not throughReceiver or _anyDark(cells[0], dimensionId):
        return
    if any((dimensionId, cell) in _written or strengthAt(cell, dimensionId) > 0 for cell in cells):
        return
    refresh(cells[0], dimensionId, powered=False, sure=True)
    _blinks[(dimensionId, cells[0])] = [settle, True]
    later(1, _blinkPassed, cells[0], dimensionId)
    later(CONFIRM_TICKS, _blinkOver, cells[0], dimensionId)


def _blinkPassed(pos, dimensionId):
    if (dimensionId, pos) in _blinks:
        _blinks[(dimensionId, pos)][1] = False


def _blinkOver(pos, dimensionId):
    blink = _blinks.pop((dimensionId, pos), None)
    if blink is not None:
        blink[0](pos, dimensionId)


def blinking(pos, dimensionId):
    return (dimensionId, pos) in _blinks and _blinks[(dimensionId, pos)][1]


def deferred(pos, dimensionId, settle):
    if not later:
        return False
    later(CONFIRM_TICKS, settle, pos, dimensionId)
    return True


def waiting(pos, dimensionId, settle):
    return (dimensionId, pos) in _blinks or _dawning(pos, dimensionId, settle)


def _dawning(pos, dimensionId, settle):
    if not _anyDark(pos, dimensionId):
        return False
    later(WAIT_TICKS, settle, pos, dimensionId)
    return True
