# -*- coding: utf-8 -*-

import math

from . import Palettes

COMMANDS = ("railways", "snr")
TRAIN_UUID, SPLIT_TRAIN, FILL_PAINT, COUNT_PAINT = "train_uuid", "split_train", "fill_paint", "count_paint"
IDENTIFY_TRAIN = "identify_train"
IDENTIFY_REACH = 32.0
CONFIG = "config"
SHADOW_REALM = "shadow_realm"
REPLACE = "replace"
MAX_VOLUME = 32768

TEXTS = {
    "unknown": "认不出的子命令",
    "train_uuid.success": "列车「%s」的 id：%s，同名的共 %d 列",
    "train_uuid.missing": "没有名字是 %s 的列车",
    "identify.success": "准星指着的列车：「%s」，id：%s，车主：%s",
    "identify.missing": "准星没有指着列车",
    "identify.no_owner": "不在线",
    "split.none": "没有找到列车",
    "split.failed": "拆不开这列车：%s",
    "split.success": "列车「%s」拆好了",
    "split.too_short": "节数不够拆",
    "split.handcar": "人力轨道车不能拆",
    "split.not_loaded": "有车厢没加载，走近了再拆",
    "fill.success": "成功填充了 %d 个方块",
    "fill.failed": "没有方块被填充",
    "fill.toobig": "指定区域内的方块太多（最大值为 %d，指定值为 %d）",
    "fill.bad_pos": "坐标不对",
    "fill.bad_color": "认不出的颜色：%s",
    "fill.need_color": "replace 之后要写只换的颜色",
    "count.success": "已找到 %d 个目标色块。",
    "shadow.no_train": "没有 id 或名字是 %s 的列车",
    "shadow.same_name": "名字是 %s 的列车有 %d 列，要写 id（准星指着它用 identify_train 查）",
    "shadow.bad_key": "暗影名「%s」不合规：写成 命名空间:路径，只用小写字母、数字、下划线、点、横线（路径另可 /）",
    "shadow.duplicate": "暗影名「%s」已经有列车在用",
    "shadow.banished": "列车「%s」已被驱逐到暗影领域",
    "shadow.not_saved": "列车「%s」存不进世界数据，留在原处",
    "shadow.not_changed": "世界数据写不进去，暗影列车「%s」没有动",
    "shadow.missing": "没有暗影名为「%s」的列车。存着的有：%s",
    "shadow.list": "暗影领域里存着：%s",
    "shadow.empty": "暗影领域里没有列车",
    "shadow.restore_hint": "拿扳手点一下轨道，把「%s」放回来",
    "shadow.killed": "暗影列车「%s」已被永久移除",
    "player_only": "只有玩家能用这个子命令",
    "shadow.bad_action": "认不出的操作：%s（banish / restore / kill）",
}


def text(key, *values):
    return TEXTS[key] % values if values else TEXTS[key]


def plain(value):
    try:
        if isinstance(value, unicode):
            return value.encode("utf-8")
    except NameError:
        pass
    return value


def values(args):
    out = []
    for entry in args or ():
        out.append(plain(entry.get("value")) if isinstance(entry, dict) else None)
    return out


def cellOf(value):
    if not isinstance(value, (tuple, list)) or len(value) != 3:
        return None
    cell = []
    for component in value:
        if isinstance(component, bool) or not isinstance(component, (int, float)) or component != component \
                or abs(component) >= 2147483648:
            return None
        cell.append(int(math.floor(component)))
    return tuple(cell)


def region(first, second):
    low = tuple(min(first[i], second[i]) for i in range(3))
    high = tuple(max(first[i], second[i]) for i in range(3))
    volume = (high[0] - low[0] + 1) * (high[1] - low[1] + 1) * (high[2] - low[2] + 1)
    return low, high, volume


def cells(low, high):
    for z in range(low[2], high[2] + 1):
        for y in range(low[1], high[1] + 1):
            for x in range(low[0], high[0] + 1):
                yield x, y, z


def isColor(value):
    return value in Palettes.COLORS


def colorOf(blockName):
    found = Palettes.styleOf(blockName)
    return found[1] if found else None


def positiveCount(value, default=1):
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        return None
    return value
