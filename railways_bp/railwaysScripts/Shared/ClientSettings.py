# -*- coding: utf-8 -*-

PARTICLE, OTHER, CHOICE = "particle", "other", "choice"
SECTION = "railways:railways"
SECTION_TITLE = "汽鸣铁道"

SMOKE = "railways:smokestack_smoke"
SMOKE_TYPE = "railways:smoke_type"
OLD_LIFETIME = "railways:old_smoke_lifetime"
OLD_QUALITY = "railways:old_smoke_quality"
OLD_THICKER = "railways:old_smoke_thicker"
SMOKE_AMOUNT = "railways:smoke_amount"
FASTER_PUFFS = "railways:smoke_faster_puffs"
STEAM = "railways:smoke_steam"
COUPLER_DEBUG = "railways:coupler_debug"
SPY_SCANLINES = "railways:spy_scanlines"
ANIMATED_FLYWHEELS = "railways:animated_flywheels"

_AMOUNTS = (("off", 0.0), ("p25", 0.25), ("p50", 0.5), ("p75", 0.75), ("p100", 1.0), ("p150", 1.5), ("p200", 2.0),
            ("p300", 3.0), ("p500", 5.0), ("p1000", 10.0))


_LIFETIMES = (("t20", 20), ("t100", 100), ("t250", 250), ("t500", 500), ("t750", 750), ("t1000", 1000))


def _number(value):
    return ("%g" % value) if value else "不冒"


ROWS = [
    (SMOKE, "烟筒 · 冒烟", PARTICLE, True, None),
    (SMOKE_TYPE, "烟筒 · 烟的样式", CHOICE, "cartoon", [("cartoon", "卡通"), ("vanilla", "原版营火烟"), ("old", "旧版")]),
    (SMOKE_AMOUNT, "车上烟筒 · 冒烟量", CHOICE, "p75", [(choice, _number(value)) for choice, value in _AMOUNTS]),
    (FASTER_PUFFS, "车上烟筒 · 小快烟", PARTICLE, True, None),
    (STEAM, "车上烟筒 · 蒸汽（不论颜色都冒）", OTHER, False, None),
    (OLD_LIFETIME, "旧版烟 · 车上的烟飘多久", CHOICE, "t500", [(choice, "%g 秒" % (ticks / 20.0)) for choice, ticks in _LIFETIMES]),
    (OLD_QUALITY, "旧版烟 · 贴图精度", CHOICE, "high",
     [("low", "低（16 像素）"), ("medium", "中（32 像素）"), ("high", "高（64 像素）"), ("ultra", "极高（256 像素）")]),
    (OLD_THICKER, "旧版烟 · 更浓（每团多两层）", OTHER, True, None),
    (COUPLER_DEBUG, "连挂器 · 护目镜扩展调试信息", OTHER, False, None),
    (SPY_SCANLINES, "侦察附身 · 扫描线滤镜", OTHER, True, None),
    (ANIMATED_FLYWHEELS, "飞轮 · 列车上随车速转", OTHER, True, None),
]
_ROWS = dict((row[0], row) for row in ROWS)


def default(key):
    return _ROWS[key][3]


def normalized(key, value):
    _key, _title, kind, fallback, options = _ROWS[key]
    if kind == CHOICE:
        return value if value in [choice for choice, _text in options] else fallback
    return value if isinstance(value, bool) else fallback


def oldLifetime(choice):
    return dict(_LIFETIMES).get(choice, dict(_LIFETIMES)[default(OLD_LIFETIME)])


def smokeAmount(choice):
    return dict(_AMOUNTS).get(choice, dict(_AMOUNTS)[default(SMOKE_AMOUNT)])
