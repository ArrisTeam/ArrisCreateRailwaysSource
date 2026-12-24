# -*- coding: utf-8 -*-

from collections import OrderedDict

BOOL, INT, FLOAT = "bool", "int", "float"
CONFIG_KEY = "railways:server_config"
RESET = "default"
SET = "set"

OPTIONS = OrderedDict([
    ("creeperTrackDamage", (BOOL, False, None, "苦力怕、恶魂火球炸得掉轨道")),
    ("handcarHungerMultiplier", (FLOAT, 0.01, (0.0, 1.0), "开人力轨道车的饥饿倍率（每刻 |车速| × 倍率）")),
    ("mustOwnBoundTrain", (BOOL, False, None, "指挥哨只能绑自己的列车，在跑手动时刻表的列车只有车主叫得动")),
    ("maxConductorVentLength", (INT, 64, (1, 2147483647), "机器人通道一次最多走多少格")),
    ("strictCoupler", (BOOL, False, None, "连挂器的两个点要在同一条边或相邻的两条边上")),
    ("simplifiedPlacement", (BOOL, True, None, "简化的臂板信号机放置（没有倒挂）")),
    ("flipYellowOrder", (BOOL, False, None, "倒挂的臂板信号机往上找信号灯时黄色的颠倒到上面")),
    ("realisticTrains", (BOOL, False, None, "没燃料的列车（不是人力轨道车）最高速与过弯最高速降到 1/20")),
    ("realisticFuelTanks", (BOOL, True, None, "燃料储罐只收燃料（水等别的流体灌不进去）")),
    ("rollersClearSnow", (BOOL, True, None, "开路模式的压路机开过轨道时清掉轨道上积的雪")),
    ("switchPlacementRange", (INT, 64, (16, 128), "转辙器离选定的轨道最远多少格放得下")),
    ("flipDistantSwitches", (BOOL, True, None, "开列车接近黄铜转辙器时按住跳跃，把它扳到要去的方向")),
    ("unlimitedCreativeRelocation", (BOOL, False, None, "创造模式的玩家拿扳手挪车不受离起点 24 格的限制")),
])
_TRUE = ("true", "on", "yes", "1", "是", "开")
_FALSE = ("false", "off", "no", "0", "否", "关")

TEXTS = {
    "list": "汽鸣铁道的服务端配置：",
    "line": "%s = %s（缺省 %s）：%s",
    "set": "%s 改成了 %s",
    "reset": "%s 回到缺省 %s",
    "not_saved": "%s 没有改：世界数据写不进去",
    "unknown": "没有这一项配置：%s",
    "bad_value": "%s 的值不对：%s（%s）",
    "number_only": "%s 是数值项：写 set 再写%s",
    "switch_only": "%s 是开关项：写 true 或 false",
}


def text(key, *values):
    return TEXTS[key] % values if values else TEXTS[key]


def keyOf(name):
    word = _word(name)
    for key in OPTIONS:
        if key.lower() == word:
            return key
    return None


def commandNames():
    return [key.lower() for key in OPTIONS]


def commandWords():
    return ["true", "false", RESET, SET]


def commandValue(key, word, number):
    kind = OPTIONS[key][0]
    word = _word(word)
    if kind == BOOL:
        if word == SET:
            return None, text("switch_only", key)
        value, error = parse(key, word)
        raw = word
    else:
        if word != SET or number is None:
            return None, text("number_only", key, _expect(key))
        value, error = parse(key, number)
        raw = "%g" % number if isinstance(number, float) else _word(number)
    if error is not None:
        return None, text("bad_value", key, raw, error)
    return value, None


def default(key):
    return OPTIONS[key][1]


def show(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return ("%.6f" % value).rstrip("0").rstrip(".") if value != int(value) else "%.1f" % value
    return str(value)


def _expect(key):
    kind, _default, bounds, _desc = OPTIONS[key]
    if kind == BOOL:
        return "true 或 false"
    if bounds is None:
        return "数字"
    return "%s～%s 的%s" % (show(bounds[0]) if kind == FLOAT else bounds[0], show(bounds[1]) if kind == FLOAT else bounds[1],
                          "整数" if kind == INT else "数")


def _word(raw):
    if raw is None:
        return ""
    try:
        if isinstance(raw, unicode):
            raw = raw.encode("utf-8")
    except NameError:
        pass
    return str(raw).strip().lower()


def parse(key, raw):
    kind, _default, bounds, _desc = OPTIONS[key]
    word = _word(raw)
    if kind == BOOL:
        if word in _TRUE:
            return True, None
        if word in _FALSE:
            return False, None
        return None, _expect(key)
    try:
        value = float(word)
    except ValueError:
        return None, _expect(key)
    if value != value or value in (float("inf"), float("-inf")):
        return None, _expect(key)
    if kind == INT:
        if value != int(value):
            return None, _expect(key)
        value = int(value)
    else:
        value = float("%.7g" % value)
    if bounds is not None and not bounds[0] <= value <= bounds[1]:
        return None, _expect(key)
    return value, None


def sanitized(data):
    out = {}
    for key in OPTIONS:
        if isinstance(data, dict) and key in data:
            value, error = parse(key, show(data[key]) if not isinstance(data[key], str) else data[key])
            if error is None:
                out[key] = value
    return out
