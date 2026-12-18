# -*- coding: utf-8 -*-

import math

REQUEST = "RailwaysSwitchHints"
REPLY = "RailwaysSwitchHintsReply"
RANGE = 64.0
QUERY_INTERVAL = 10
STALE_TICKS = 40
MAX_BOXES = 32
MAX_LINES = 48
LINE_LIFT = 0.4
BOX_LIFT = 0.5
LINE_WIDTH = 1.0 / 16
ACTIVE_COLOR = (0.0, 203 / 255.0, 150 / 255.0)
OTHER_COLOR = (1.0, 50 / 255.0, 150 / 255.0)


def _round(vector):
    return [round(float(v), 3) for v in vector]


def junctionBox(base, neighbors):
    if not 2 < len(neighbors) <= 4:
        return None
    offsets = []
    for other in neighbors:
        delta = [float(other[i]) - float(base[i]) for i in range(3)]
        length = math.sqrt(sum(v * v for v in delta))
        offsets.append([v / length for v in delta] if length > 1e-9 else [0.0, 0.0, 0.0])
    average = [sum(offset[i] for offset in offsets) for i in range(3)]
    farthest, best = [0.0, 0.0, 0.0], 0.0
    for offset in offsets:
        distance = sum((offset[i] - average[i]) ** 2 for i in range(3))
        if distance > best:
            farthest, best = offset, distance
    center = [float(base[0]) + farthest[0] / 2, float(base[1]) + farthest[1] / 2 + BOX_LIFT, float(base[2]) + farthest[2] / 2]
    return tuple(v - 0.5 for v in center), tuple(v + 0.5 for v in center)


def exitLines(switchPoint, exits, active):
    start = (float(switchPoint[0]), float(switchPoint[1]) + LINE_LIFT, float(switchPoint[2]))
    lines = []
    for exit_ in exits:
        end = (float(exit_[0]), float(exit_[1]) + LINE_LIFT, float(exit_[2]))
        lines.append((start, end, active is not None and tuple(exit_) == tuple(active)))
    return lines


def _colorInPhase(phase, progress):
    phase %= 6
    if phase <= 1:
        return 0
    if phase == 2:
        return progress
    if phase <= 4:
        return 255
    return 255 - progress


def graphColor(graphId):
    step = 2166136261
    for char in str(graphId):
        step = ((step ^ ord(char)) * 16777619) & 0xFFFFFFFF
    local = step % 1536
    progress, phase = local % 256, local // 256
    return (_colorInPhase(phase + 4, progress) / 255.0, _colorInPhase(phase + 2, progress) / 255.0,
            _colorInPhase(phase, progress) / 255.0)


def reply(boxes, lines):
    return {"b": [[_round(lo), _round(hi), _round(color)] for lo, hi, color in boxes[:MAX_BOXES]],
            "l": [[_round(a), _round(b), 1 if active else 0] for a, b, active in lines[:MAX_LINES]]}


def _vector(value):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        return None
    try:
        return tuple(float(v) for v in value)
    except (TypeError, ValueError):
        return None


def parseReply(data):
    boxes, lines = [], []
    if not isinstance(data, dict):
        return boxes, lines
    for entry in (data.get("b") or [])[:MAX_BOXES]:
        if isinstance(entry, (list, tuple)) and len(entry) == 3:
            lo, hi, color = _vector(entry[0]), _vector(entry[1]), _vector(entry[2])
            if lo and hi and color:
                boxes.append((lo, hi, color))
    for entry in (data.get("l") or [])[:MAX_LINES]:
        if isinstance(entry, (list, tuple)) and len(entry) == 3:
            start, end = _vector(entry[0]), _vector(entry[1])
            if start and end:
                lines.append((start, end, bool(entry[2])))
    return boxes, lines
