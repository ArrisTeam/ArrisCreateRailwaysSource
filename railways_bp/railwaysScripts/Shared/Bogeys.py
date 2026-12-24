# -*- coding: utf-8 -*-

from collections import OrderedDict

SMALL = "create:small"
LARGE = "create:large"
STANDARD_GROUP = "create:standard"
STANDARD_TRACK = "create:standard"
WIDE_TRACK = "railways:wide_gauge"
NARROW_TRACK = "railways:narrow_gauge"
MONORAIL_TRACK = "railways:monorail"
INVISIBLE_TRACKS = (STANDARD_TRACK, WIDE_TRACK, NARROW_TRACK, MONORAIL_TRACK)
INVISIBLE_MONO_TRACKS = (MONORAIL_TRACK, WIDE_TRACK, NARROW_TRACK, STANDARD_TRACK)

_UP = 7.0 / 32.0

BLOCKS = OrderedDict([
    ("mono_bogey", (SMALL, 6.0 / 16.0, 2.0, 1.0, "monobogey", MONORAIL_TRACK)),
    ("invisible_bogey", (SMALL, 6.5 / 16.0, 2.0, 1.0, "invisible", STANDARD_TRACK)),
    ("invisible_mono_bogey", (SMALL, 6.0 / 16.0, 2.0, 1.0, "invisible_monobogey", MONORAIL_TRACK)),
    ("singleaxle_bogey", (SMALL, 6.5 / 16.0, 2.0, 24.0 / 32.0, "singleaxle", STANDARD_TRACK)),
    ("doubleaxle_bogey", (SMALL, 6.5 / 16.0, 2.0, 1.0, "passenger", STANDARD_TRACK)),
    ("large_platform_doubleaxle_bogey", (SMALL, 6.5 / 16.0, 2.0, 1.0, "passenger", STANDARD_TRACK)),
    ("tripleaxle_bogey", (SMALL, 6.5 / 16.0, 2.0, 48.0 / 32.0, "heavyweight", STANDARD_TRACK)),
    ("wide_doubleaxle_bogey", (SMALL, 6.5 / 16.0, 2.0, 48.0 / 32.0, "wide_default", WIDE_TRACK)),
    ("wide_scotch_bogey", (LARGE, 12.5 / 16.0, 2.0, 36.0 / 32.0, "wide_default", WIDE_TRACK)),
    ("wide_comically_large_bogey", (LARGE, 22.5 / 16.0, 2.0, 36.0 / 32.0, "wide_comically_large", WIDE_TRACK)),
    ("narrow_small_bogey", (SMALL, 6.5 / 16.0, 2.0, 1.0, "narrow_default", NARROW_TRACK)),
    ("narrow_scotch_bogey", (LARGE, 8.75 / 16.0, 2.0, 1.0, "narrow_default", NARROW_TRACK)),
    ("narrow_double_scotch_bogey", (LARGE, 8.75 / 16.0, 2.0, 38.0 / 32.0, "narrow_double_scotch", NARROW_TRACK)),
    ("medium_bogey", (SMALL, 6.5 / 16.0, 2.0, 1.0, "medium_standard", STANDARD_TRACK)),
    ("medium_triple_wheel", (SMALL, 6.5 / 16.0, 2.0, 48.0 / 32.0, "medium_triple_wheel", STANDARD_TRACK)),
    ("medium_quadruple_wheel", (SMALL, 6.5 / 16.0, 4.0, 72.0 / 32.0, "medium_quadruple_wheel", STANDARD_TRACK)),
    ("medium_quintuple_wheel", (SMALL, 6.5 / 16.0, 4.0, 96.0 / 32.0, "medium_quintuple_wheel", STANDARD_TRACK)),
    ("medium_2_0_2_trailing", (SMALL, 6.5 / 16.0, 2.0, 30.0 / 32.0, "medium_2_0_2_trailing", STANDARD_TRACK)),
    ("medium_4_0_4_trailing", (SMALL, 6.5 / 16.0, 2.0, 24.0 / 32.0, "medium_4_0_4_trailing", STANDARD_TRACK)),
    ("large_create_styled_0_4_0", (LARGE, 12.5 / 16.0, 2.0, 60.0 / 32.0, "large_create_style_0_4_0", STANDARD_TRACK)),
    ("large_create_styled_0_6_0", (LARGE, 12.5 / 16.0, 2.0, 86.0 / 32.0, "large_create_style_0_6_0", STANDARD_TRACK)),
    ("large_create_styled_0_8_0", (LARGE, 12.5 / 16.0, 4.0, 115.0 / 32.0, "large_create_style_0_8_0", STANDARD_TRACK)),
    ("large_create_styled_0_10_0", (LARGE, 12.5 / 16.0, 4.0, 140.0 / 32.0, "large_create_style_0_10_0",
                                    STANDARD_TRACK)),
    ("large_create_styled_0_12_0", (LARGE, 12.5 / 16.0, 6.0, 172.0 / 32.0, "large_create_style_0_12_0",
                                    STANDARD_TRACK)),
])

STYLES = OrderedDict([
    ("monobogey", ("railways:monobogey", ("mono_bogey",), "单轨")),
    ("invisible", (STANDARD_GROUP, ("invisible_bogey",), "隐形")),
    ("invisible_monobogey", ("railways:monobogey", ("invisible_mono_bogey",), "隐形单轨")),
    ("singleaxle", ("railways:singleaxles", ("singleaxle_bogey",), "单轴")),
    ("leafspring", ("railways:singleaxles", ("singleaxle_bogey",), "钢板弹簧")),
    ("coilspring", ("railways:singleaxles", ("singleaxle_bogey",), "螺旋弹簧")),
    ("freight", ("railways:doubleaxles", ("large_platform_doubleaxle_bogey",), "货运")),
    ("archbar", ("railways:doubleaxles", ("large_platform_doubleaxle_bogey",), "弓形杆")),
    ("passenger", ("railways:doubleaxles", ("doubleaxle_bogey",), "客运")),
    ("modern", ("railways:doubleaxles", ("doubleaxle_bogey",), "现代")),
    ("blomberg", ("railways:doubleaxles", ("doubleaxle_bogey",), "布隆伯格")),
    ("y25", ("railways:doubleaxles", ("large_platform_doubleaxle_bogey",), "Y25")),
    ("heavyweight", ("railways:tripleaxles", ("tripleaxle_bogey",), "重型")),
    ("radial", ("railways:tripleaxles", ("tripleaxle_bogey",), "径向")),
    ("wide_default", (STANDARD_GROUP, ("wide_doubleaxle_bogey", "wide_scotch_bogey"), "宽轨")),
    ("wide_comically_large", (STANDARD_GROUP, ("wide_comically_large_bogey",), "巨大")),
    ("narrow_default", (STANDARD_GROUP, ("narrow_small_bogey", "narrow_scotch_bogey"), "窄轨")),
    ("narrow_double_scotch", (STANDARD_GROUP, ("narrow_double_scotch_bogey",), "双止转轭")),
    ("medium_standard", ("railways:doubleaxles", ("medium_bogey",), "中型经典车轮")),
    ("medium_single_wheel", ("railways:singleaxles", ("medium_bogey",), "中型单轴车轮")),
    ("medium_triple_wheel", ("railways:tripleaxles", ("medium_triple_wheel",), "中型三轴车轮")),
    ("medium_quadruple_wheel", ("railways:quadrupleaxles", ("medium_quadruple_wheel",), "中型四轴车轮")),
    ("medium_quintuple_wheel", ("railways:quintupleaxles", ("medium_quintuple_wheel",), "中型五轴车轮")),
    ("medium_2_0_2_trailing", ("railways:singleaxles", ("medium_2_0_2_trailing",), "中型2-0-2从轮")),
    ("medium_4_0_4_trailing", ("railways:doubleaxles", ("medium_4_0_4_trailing",), "中型4-0-4从轮")),
    ("medium_6_0_6_trailing", ("railways:tripleaxles", ("medium_triple_wheel",), "中型6-0-6从轮")),
    ("medium_6_0_6_tender", ("railways:tripleaxles", ("medium_triple_wheel",), "中型6-0-6煤水车")),
    ("medium_8_0_8_tender", ("railways:quadrupleaxles", ("medium_quadruple_wheel",), "中型8-0-8煤水车")),
    ("medium_10_0_10_tender", ("railways:quintupleaxles", ("medium_quintuple_wheel",), "中型10-0-10煤水车")),
    ("large_create_style_0_4_0", ("railways:doubleaxles", ("large_create_styled_0_4_0",), "大型0-4-0标准")),
    ("large_create_style_0_6_0", ("railways:tripleaxles", ("large_create_styled_0_6_0",), "大型0-6-0标准")),
    ("large_create_style_0_8_0", ("railways:quadrupleaxles", ("large_create_styled_0_8_0",), "大型0-8-0标准")),
    ("large_create_style_0_10_0", ("railways:quintupleaxles", ("large_create_styled_0_10_0",), "大型0-10-0标准")),
    ("large_create_style_0_12_0", ("railways:sextupleaxles", ("large_create_styled_0_12_0",), "大型0-12-0标准")),
])


STANDARD_STYLE = "create:standard"
MENU = OrderedDict([
    ("standard", ("标准样式", ("invisible", "wide_comically_large", STANDARD_STYLE, "narrow_double_scotch"))),
    ("singleaxles", ("单轴", ("singleaxle", "coilspring", "leafspring", "medium_single_wheel", "medium_2_0_2_trailing"))),
    ("doubleaxles", ("二轴", ("modern", "blomberg", "y25", "freight", "passenger", "archbar", "medium_standard",
                            "medium_4_0_4_trailing", "large_create_style_0_4_0"))),
    ("tripleaxles", ("三轴", ("heavyweight", "radial", "medium_6_0_6_trailing", "medium_6_0_6_tender",
                            "large_create_style_0_6_0"))),
    ("quadrupleaxles", ("四轴", ("medium_quadruple_wheel", "medium_8_0_8_tender", "large_create_style_0_8_0"))),
    ("quintupleaxles", ("五轴", ("medium_quintuple_wheel", "medium_10_0_10_tender", "large_create_style_0_10_0"))),
    ("sextupleaxles", ("六轴", ("large_create_style_0_12_0",))),
])
MENU_TITLE = "转向架预览"
STANDARD_TITLE = "标准"
ICONS = "textures/railways/gui/bogey_icons"
MENU_TEXTURE = "textures/railways/gui/bogey_menu"
INDICATOR_GREEN = "textures/railways/gui/bogey_menu_indicator_green"
INDICATOR_RED = "textures/railways/gui/bogey_menu_indicator_red"
FAVORITES_TITLE = "收藏"
FAVORITE_ICON = "textures/railways/gui/bogey_menu_favorite"
FAVORITED_ICON = "textures/railways/gui/bogey_menu_favorited"
BUTTON_TEXTURES = ("textures/railways/gui/bogey_menu_button", "textures/railways/gui/bogey_menu_button_hover",
                   "textures/railways/gui/bogey_menu_button_down")
DEFAULT_PREVIEW_SCALE = 23.0
PREVIEW_SCALES = {
    "wide_comically_large": 17.0,
    "heavyweight": 20.0, "radial": 20.0, "medium_6_0_6_trailing": 20.0, "medium_6_0_6_tender": 20.0,
    "large_create_style_0_6_0": 20.0, "medium_quadruple_wheel": 19.0, "medium_8_0_8_tender": 19.0,
    "large_create_style_0_8_0": 17.0, "medium_quintuple_wheel": 17.0, "medium_10_0_10_tender": 17.0,
    "large_create_style_0_10_0": 15.0, "large_create_style_0_12_0": 13.0,
}
SIZE_PREVIEW_SCALES = {("wide_default", SMALL): 20.0}
INVISIBLE_STYLES = ("invisible", "invisible_monobogey")
GOGGLE_BLOCKS = tuple(block for block in BLOCKS if block not in ("mono_bogey", "invisible_bogey", "invisible_mono_bogey"))


SUB_STYLES = {STANDARD_STYLE: ("wide_default", "narrow_default")}
GAUGE_MAPPINGS = ((STANDARD_STYLE, WIDE_TRACK, "wide_default"), (STANDARD_STYLE, NARROW_TRACK, "narrow_default"))
STANDARD_MAPPINGS = (("narrow_double_scotch", STANDARD_STYLE), ("wide_comically_large", STANDARD_STYLE))
MONORAIL_MAPPINGS = (("invisible", MONORAIL_TRACK, "invisible_monobogey"),)
CONNECTOR_UP = {"mono_bogey": 11.0 / 32.0, "invisible_mono_bogey": 11.0 / 32.0}
UPSIDE_DOWN_STATE = "railways:upside_down"
UPSIDE_DOWN_UP = {"mono_bogey": 21.0 / 32.0, "invisible_mono_bogey": 21.0 / 32.0}
FIT_TRACKS = {"invisible_bogey": (STANDARD_TRACK, WIDE_TRACK, NARROW_TRACK), "invisible_mono_bogey": (MONORAIL_TRACK,)}


def menuStyleId(entry):
    return entry if ":" in entry else styleOf(entry)


def menuTitle(entry):
    return STANDARD_TITLE if entry == STANDARD_STYLE else STYLES[entry][2]


def trackTypesOf(block):
    if block == "invisible_bogey":
        return INVISIBLE_TRACKS
    if block == "invisible_mono_bogey":
        return INVISIBLE_MONO_TRACKS
    return (BLOCKS[block][5],)


def _fits(entry, trackType):
    if entry == STANDARD_STYLE:
        return trackType == STANDARD_TRACK
    return any(trackType in trackTypesOf(block) for block in STYLES[entry][1])


def gaugesOf(entry):
    styles = (entry,) + SUB_STYLES.get(entry, ())
    return tuple(any(_fits(style, trackType) for style in styles) for trackType in (NARROW_TRACK, STANDARD_TRACK, WIDE_TRACK))


PREVIEW_CYCLE_SECONDS = 2.0


def previewCycle(entry):
    scale = PREVIEW_SCALES.get(entry, DEFAULT_PREVIEW_SCALE) / DEFAULT_PREVIEW_SCALE
    frames = []
    for style in (entry,) + SUB_STYLES.get(entry, ()):
        if style == STANDARD_STYLE:
            frames += [("create:bogey", {"variable.bg_top": 1.0, "variable.bg_large": large}, scale) for large in (0.0, 1.0)]
            continue
        molang = {"variable.bg_preview": 1.0, "variable.bg_preview_style": float(variantOf(style))}
        for block in STYLES[style][1]:
            own = SIZE_PREVIEW_SCALES.get((style, BLOCKS[block][0]))
            frames.append((trainVisualOf(block), dict(molang), scale if own is None else own / DEFAULT_PREVIEW_SCALE))
    return frames


def previewOf(entry):
    return previewCycle(entry)[0]


def iconOf(entry):
    return "%s/%s" % (ICONS, "default" if entry == STANDARD_STYLE else entry)


def menuEntries():
    return [entry for _title, entries in MENU.values() for entry in entries]


def favoriteEntries(stored):
    known = set(menuEntries())
    out = []
    for entry in stored if isinstance(stored, (list, tuple)) else ():
        if entry in known and entry not in out:
            out.append(entry)
    return out


def toggledFavorites(stored, entry):
    current = favoriteEntries(stored)
    if entry in current:
        current.remove(entry)
    elif entry in set(menuEntries()):
        current.append(entry)
    return current


def menuStyles():
    return frozenset(menuStyleId(entry) for _title, entries in MENU.values() for entry in entries)


def blockOf(name):
    return "railways:" + name


def styleOf(name):
    return "railways:" + name


def styleTitle(style, blockName):
    found = STYLES.get(str(style or "").split(":")[-1])
    if found is None:
        block = BLOCKS.get(str(blockName or "").split(":")[-1])
        found = STYLES.get(block[4]) if block is not None else None
    return found[2] if found is not None else ""


def stylesOfBlock(block):
    return [style for style, (_group, blocks, _title) in STYLES.items() if block in blocks]


def variantOf(style):
    return stylesOfBlock(STYLES[style][1][0]).index(style)


def renderKeyOf(style, block):
    if len(STYLES[style][1]) == 1:
        return style
    return "%s_%s" % (style, BLOCKS[block][0].split(":", 1)[1])


def blockEntityOf(block):
    return blockOf(block)


def trainVisualOf(block):
    return "railways:%s_visual" % block


def registerBogeys(ctx):
    from ..CreateSDK.BogeyStyleFamily import addBogeyBlock, addGaugeMapping, addStandardMapping, addStyle
    from ..CreateSDK.TrainConfig import BLOCK_BEHAVIOURS, BLOCK_COMPONENTS

    components, behaviours = BLOCK_COMPONENTS["create:small_bogey"], BLOCK_BEHAVIOURS["create:small_bogey"]
    for block, (size, radius, spacing, along, defaultStyle, trackType) in BLOCKS.items():
        invisible = block in ("invisible_bogey", "invisible_mono_bogey")
        valid = trackTypesOf(block) if invisible else None
        hanging = block in UPSIDE_DOWN_UP
        addBogeyBlock(blockOf(block), size, radius, wheelSpacing=spacing, connector=(CONNECTOR_UP.get(block, _UP), along),
                      trackType=trackType, defaultStyle=styleOf(defaultStyle), validTrackTypes=valid, coupler=not invisible,
                      fitTrackTypes=FIT_TRACKS.get(block), upsideDownState=UPSIDE_DOWN_STATE if hanging else None,
                      upsideDownConnector=(UPSIDE_DOWN_UP[block], along) if hanging else None)
        ctx.ext.registerBlock(blockOf(block), components=list(components), behaviours=list(behaviours))
    for style, (group, blocks, title) in STYLES.items():
        sizes = dict((BLOCKS[block][0], blockOf(block)) for block in blocks)
        visuals = dict((BLOCKS[block][0], trainVisualOf(block)) for block in blocks)
        addStyle(styleOf(style), group, sizes, trainVisual=visuals if len(blocks) > 1 else visuals[BLOCKS[blocks[0]][0]],
                 variant=variantOf(style), displayName=title)
    for style, trackType, gaugeStyle in GAUGE_MAPPINGS:
        addGaugeMapping(menuStyleId(style), trackType, styleOf(gaugeStyle))
    for gaugeStyle, standardStyle in STANDARD_MAPPINGS:
        addStandardMapping(styleOf(gaugeStyle), menuStyleId(standardStyle))
    for style, trackType, monoStyle in MONORAIL_MAPPINGS:
        addGaugeMapping(styleOf(style), trackType, styleOf(monoStyle), reverse=False)
