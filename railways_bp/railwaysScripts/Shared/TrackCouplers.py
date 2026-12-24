# -*- coding: utf-8 -*-

import math

BLOCK = "railways:track_coupler"
POINT_TYPE = "railways:coupler"
STATE_MODE = "railways:mode"
BOTH, COUPLING, DECOUPLING = "both", "coupling", "decoupling"
MODES = (BOTH, COUPLING, DECOUPLING)
NONE = "none"
SPACING_MIN, SPACING_MAX, SPACING_DEFAULT = 3, 15, 5
ACTIVATED_TICKS = 8
WHEEL_REACH_SQ = 0.8 * 0.8
CLIPBOARD_KEY = "Coupler"
SOURCE_ID = "railways:track_coupler_info"
SOURCE_REFRESH_TICKS = 40
OVERLAY_ENTITY = "railways:coupler_overlay"
OVERLAY_BOTH, OVERLAY_COUPLE, OVERLAY_DECOUPLE, OVERLAY_NONE = 0, 1, 2, 3
OVERLAY_TEXTURES = ("track_coupler_indicator_both", "track_coupler_indicator_couple",
                    "track_coupler_indicator_decouple", "track_coupler_indicator_none")
SIDE_TEXTURES = {BOTH: "coupler_box_dual", COUPLING: "coupler_box_coupling", DECOUPLING: "coupler_box_decoupling"}

ERROR_ALIGNMENT = "tooltip.coupler.error.carriage_alignment"
ERROR_ORIENTATION = "tooltip.coupler.error.carriage_orientation"
ERROR_MISSING = "tooltip.coupler.error.missing_train"
ERROR_MODE = "tooltip.coupler.error.mode_not_permitted"
PROBLEM_SHAPES = "debug.coupler.shapes"
PROBLEM_MISSING = "debug.coupler.missing"
PROBLEM_NO_GRAPH = "debug.coupler.no_graph"
PROBLEM_GRAPHS = "debug.coupler.graphs"
PROBLEM_NO_EDGE = "debug.coupler.no_edge"
PROBLEM_EDGES = "debug.coupler.edges"
NO_TRAIN = "无"
TEXTS = {
    "coupler.edge_spacing": "转向架间距",
    "coupler.mode.both": "-> 智能",
    "coupler.mode.coupling": "-> 连挂",
    "coupler.mode.decoupling": "-> 摘车",
    "display_source.coupler.coupling": "连接模式：",
    "display_source.coupler.coupling.to": "至：",
    "display_source.coupler.decoupling": "摘车: ",
    "display_source.coupler.no_action": "无操作",
    "display_source.track_coupler_info": "列车连挂器信息",
    "tooltip.coupler.action.coupling": "操作：连挂",
    "tooltip.coupler.action.decoupling": "操作：摘车",
    "tooltip.coupler.action.none": "操作：无",
    ERROR_ALIGNMENT: "车厢尚未对齐，转向架的中心应对准轨道连挂点",
    ERROR_ORIENTATION: "所有车厢都需要朝向同一方向。提示：用扳手重新安置列车",
    ERROR_MISSING: "两车的转向架需要分别对齐两个标记",
    ERROR_MODE: "当前状态下无法进行操作",
    "tooltip.coupler.header": "连挂器信息：",
    "tooltip.coupler.mode": "连挂模式：",
    "tooltip.coupler.train1": "§l列车一：§r%s",
    "tooltip.coupler.train2": "§l列车二：§r%s",
}
PROBLEMS = {
    PROBLEM_SHAPES: "方块或轨道形状不对",
    PROBLEM_MISSING: "缺边点",
    PROBLEM_NO_GRAPH: "边点不在轨道图上",
    PROBLEM_GRAPHS: "两个边点不在同一张轨道图上",
    PROBLEM_NO_EDGE: "边点没有所在的边",
    PROBLEM_EDGES: "两个边点不在同一条边或相邻的边上",
}


def nextMode(mode):
    index = MODES.index(mode) if mode in MODES else 0
    return MODES[(index + 1) % len(MODES)]


def modeName(mode):
    return TEXTS["coupler.mode." + (mode if mode in MODES else BOTH)]


def permitted(operation, mode):
    return operation == NONE or mode == BOTH or operation == mode


def sharesNode(edgeA, edgeB):
    if not edgeA or not edgeB:
        return False
    return any(a == b for a in edgeA for b in edgeB)


def overlayIndex(pointsOk, mode):
    if not pointsOk:
        return OVERLAY_NONE
    return {COUPLING: OVERLAY_COUPLE, DECOUPLING: OVERLAY_DECOUPLE}.get(mode, OVERLAY_BOTH)


def clampSpacing(value):
    return max(SPACING_MIN, min(SPACING_MAX, int(value)))


def clipboardData(spacing):
    return {"Value": clampSpacing(spacing) - SPACING_MIN, "Row": 0}


def clipboardSpacing(data):
    try:
        return clampSpacing(int(data["Value"]) + SPACING_MIN) if "Row" in data else None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None


def spacingText(value):
    return "%dm" % int(value)


def trainName(name):
    try:
        if isinstance(name, unicode):
            return name.encode("utf-8")
    except NameError:
        pass
    return str(name)


def secondaryOffset(axis, spacing, front):
    distance = -int(spacing) * (1 if front else -1)
    offset = tuple(int(math.floor(float(component) * distance)) for component in axis)
    length = math.sqrt(sum(float(component) ** 2 for component in axis))
    return offset, int(math.floor(int(spacing) * length + 0.5))


def operationInfo(points, trainOf, onPoint, ends, mode):
    info = _operationInfo(points, trainOf, onPoint, ends, False)
    if info[0] == NONE:
        backup = info[3]
        info = _operationInfo(points, trainOf, onPoint, ends, True)
        if info[0] == NONE:
            info = (NONE, None, None, backup)
    if not permitted(info[0], mode):
        return NONE, None, None, ERROR_MODE
    return info


def _first(train, which, leading, onPoint):
    for carriage in train.carriages:
        if onPoint(carriage, which, leading):
            return carriage
    return None


def _distSq(a, b):
    return sum((float(p) - float(q)) ** 2 for p, q in zip(a, b))


def _operationInfo(points, trainOf, onPoint, ends, reversed_):
    first, second = (1, 0) if reversed_ else (0, 1)
    point1, point2 = points[first], points[second]
    if point1 is None or point2 is None or not point1[0] or not point2[0]:
        return NONE, None, None, ERROR_MISSING
    primary, secondary = trainOf(point1[1]), trainOf(point2[1])
    if primary is not None and primary is secondary:
        return _decoupling(primary, first, second, onPoint)
    if primary is None or secondary is None:
        return NONE, None, None, ERROR_MISSING
    primaryCarriage = _first(primary, first, True, onPoint)
    secondaryCarriage = _first(secondary, second, False, onPoint)
    if primaryCarriage is not None and secondaryCarriage is not None and primary.carriages.index(primaryCarriage) == 0 \
            and secondary.carriages.index(secondaryCarriage) == len(secondary.carriages) - 1:
        outer = _distSq(ends(secondaryCarriage, True), ends(primaryCarriage, False))
        inner = _distSq(ends(secondaryCarriage, False), ends(primaryCarriage, True))
        if outer < inner:
            return NONE, None, None, None
        return COUPLING, secondaryCarriage, primaryCarriage, None
    if primaryCarriage is not None and _first(secondary, second, True, onPoint) is not None:
        return NONE, None, None, ERROR_ORIENTATION
    if secondaryCarriage is not None and _first(primary, first, False, onPoint) is not None:
        return NONE, None, None, ERROR_ORIENTATION
    return NONE, None, None, ERROR_ALIGNMENT


def _decoupling(train, first, second, onPoint):
    front = _first(train, second, False, onPoint)
    if front is None:
        return NONE, None, None, ERROR_ALIGNMENT
    index = train.carriages.index(front)
    if index >= len(train.carriages) - 1:
        return NONE, None, None, ERROR_ALIGNMENT
    back = train.carriages[index + 1]
    if onPoint(back, first, True):
        return DECOUPLING, front, back, None
    return NONE, None, None, ERROR_ALIGNMENT


def wheelOnPoint(couplerIsPrimary, wheelPoints, targetPos, upsideDown=False):
    if not couplerIsPrimary:
        return False
    a, b = wheelPoints
    wheel = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0 + (2.0 if upsideDown else 0.0), (a[2] + b[2]) / 2.0)
    spot = (targetPos[0] + 0.5, targetPos[1] + 1.0, targetPos[2] + 0.5)
    return _distSq(wheel, spot) < WHEEL_REACH_SQ


def actionText(operation):
    return TEXTS["tooltip.coupler.action." + (operation if operation in (COUPLING, DECOUPLING) else NONE)]


def _stripColon(text):
    colon = "："
    return text[:-len(colon)] if text.endswith(colon) else text


def goggleRows(mode, train1, train2, operation, error, problem=""):
    rows = [
        {"label": "", "value": TEXTS["tooltip.coupler.header"], "unit": "", "color": "white"},
        {"label": _stripColon(TEXTS["tooltip.coupler.mode"]), "value": modeName(mode), "unit": "", "color": "yellow"},
        {"label": "", "value": TEXTS["tooltip.coupler.train1"] % (train1 or NO_TRAIN), "unit": "", "color": "gold"},
        {"label": "", "value": TEXTS["tooltip.coupler.train2"] % (train2 or NO_TRAIN), "unit": "", "color": "gold"},
        {"label": "", "value": actionText(operation), "unit": "", "color": "green"},
    ]
    if error in TEXTS:
        rows.append({"label": "", "value": TEXTS[error], "unit": "", "color": "red"})
    if problem in PROBLEMS:
        rows.append({"label": "", "value": PROBLEMS[problem], "unit": "", "color": "gray"})
    return rows


def sourceLines(operation, frontName, backName, error):
    if operation == COUPLING:
        return [TEXTS["display_source.coupler.coupling"] + frontName, TEXTS["display_source.coupler.coupling.to"] + backName]
    if operation == DECOUPLING:
        return [TEXTS["display_source.coupler.decoupling"] + frontName]
    return [TEXTS["display_source.coupler.no_action"], TEXTS.get(error, "")]
