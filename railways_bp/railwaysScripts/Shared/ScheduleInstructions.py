# -*- coding: utf-8 -*-

import math

WAYPOINT = "railways:waypoint_destination"
REDSTONE_LINK = "railways:redstone_link"
PULSE_TICKS = 8
POWER_MIN, POWER_MAX, POWER_DEFAULT = 1, 15, 15
TEXTS = {
    "railways.schedule.instruction.waypoint_destination": "前往路径点",
    "create.schedule.instruction.waypoint_destination.summary": "到达路径点：",
    "railways.schedule.instruction.redstone_link": "无线红石信号",
    "railways.schedule.instruction.redstone_link.power": "信号强度：%s",
    "railways.schedule.instruction.redstone_link.power_edit_box": "信号强度",
    "create.logistics.firstFrequency": "频率 #1",
    "create.logistics.secondFrequency": "频率 #2",
    "create.schedule.condition.redstone_link.frequency_powered": "频率充能：",
}


def power(data):
    try:
        value = int(data.get("Power", POWER_DEFAULT))
    except (TypeError, ValueError):
        value = POWER_DEFAULT
    return max(POWER_MIN, min(POWER_MAX, value))


def waypointSpec(limitWildcards, text):
    def normalize(data):
        return {"Text": limitWildcards(text(data.get("Text")))}

    def titleLines(data, labeler):
        return ["§6" + TEXTS["create.schedule.instruction.waypoint_destination.summary"], "§f“%s”" % text(data.get("Text"))]

    return {
        "title": TEXTS["railways.schedule.instruction.waypoint_destination"], "defaultData": {"Text": ""},
        "normalize": normalize, "waypoint": True, "supportsConditions": False, "icon": "create:track_station",
        "summary": lambda data: text(data.get("Text")), "titleLines": titleLines,
        "fields": [("text", 0, 121, "Text", {})],
    }


def redstoneSpec(cleanItem, itemLabel, start=None):
    def normalize(data):
        frequency = data.get("Frequency") if isinstance(data.get("Frequency"), (list, tuple)) else []
        return {"Power": power(data),
                "Frequency": [cleanItem(frequency[i]) if i < len(frequency) else None for i in range(2)]}

    def titleLines(data, labeler):
        frequency = list(data.get("Frequency") or []) + [None, None]
        return [TEXTS["create.schedule.condition.redstone_link.frequency_powered"],
                "§7 #1 §3%s" % itemLabel(frequency[0], labeler), "§7 #2 §3%s" % itemLabel(frequency[1], labeler)]

    def secondLineTooltip(slot):
        return ["§c" + TEXTS["create.logistics.firstFrequency" if slot == 0 else "create.logistics.secondFrequency"]]

    spec = {
        "title": TEXTS["railways.schedule.instruction.redstone_link"],
        "defaultData": {"Power": POWER_DEFAULT, "Frequency": [None, None]},
        "normalize": normalize, "supportsConditions": False, "icon": "create:redstone_link",
        "slotsTargeted": 2, "slotKey": "Frequency",
        "summary": lambda data: TEXTS["railways.schedule.instruction.redstone_link.power"] % power(data),
        "titleLines": titleLines, "secondLineTooltip": secondLineTooltip,
        "fields": [("num", 20, 101, "Power", {"min": POWER_MIN, "max": POWER_MAX, "step": 1, "shiftStep": 5,
                                              "title": TEXTS["railways.schedule.instruction.redstone_link.power_edit_box"]})],
    }
    if start is not None:
        spec["start"] = start
    return spec


def pulseTarget(train):
    if not train.carriages or train.graph is None:
        return None
    point = train.carriages[0].getLeadingPoint()
    if point.edge is None or point.node1 is None:
        return None
    x, y, z = point.getPosition(train.graph)
    return point.node1.location.dimension, (int(math.floor(x)), int(math.floor(y)), int(math.floor(z)))
