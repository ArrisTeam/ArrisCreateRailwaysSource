# -*- coding: utf-8 -*-

MATERIALS = (
    "acacia", "birch", "crimson", "dark_oak", "jungle", "oak", "spruce", "warped", "blackstone", "ender", "tieless",
    "mangrove", "cherry", "bamboo", "stripped_bamboo",
)


WIDE_GAUGE = "railways:wide_gauge"
NARROW_GAUGE = "railways:narrow_gauge"
UNIVERSAL_TRACK = "railways:universal"
TRACK_TYPES = ((WIDE_GAUGE, 0.5, 2.0, False), (NARROW_GAUGE, -7.0 / 16.0, 0.5, False), (UNIVERSAL_TRACK, 0.0, 0.5, True))
OUTLINES = {NARROW_GAUGE: (4.0 / 16.0, 30.0 / 16.0)}
PHANTOM = "phantom"
MONORAIL = "monorail"
MONORAIL_TRACK = "railways:monorail"
MONORAIL_GAUGE = -0.965
MONORAIL_OVERLAY_LIFT = 14.0 / 16.0
MONORAIL_OUTLINE = (1.0, 1.0)
MONORAIL_SIGNAL_LIFT = 5.0 / 4.7
GAUGES = (("wide", WIDE_GAUGE), ("narrow", NARROW_GAUGE))
ANDESITE_BASE = "create_andesite"
GAUGE_BASES = (ANDESITE_BASE,) + MATERIALS


def gaugeMaterial(base, gauge):
    return "%s_%s" % (base, gauge)


GAUGE_MATERIALS = tuple(gaugeMaterial(base, gauge) for gauge, _trackType in GAUGES for base in GAUGE_BASES)
ALL_MATERIALS = MATERIALS + (PHANTOM,) + GAUGE_MATERIALS


TEXTURE_GROUPS = (("standard", MATERIALS + (PHANTOM,)),) + tuple(
    (gauge, tuple(gaugeMaterial(base, gauge) for base in GAUGE_BASES)) for gauge, _trackType in GAUGES)


def gaugeOf(name):
    for gauge, _trackType in GAUGES:
        suffix = "_" + gauge
        if name.endswith(suffix) and name[:-len(suffix)] in GAUGE_BASES:
            return name[:-len(suffix)], gauge
    return None


def trackTypeOf(name):
    found = gaugeOf(name)
    return dict(GAUGES)[found[1]] if found else None


def materialOf(name):
    return "railways:" + name


def itemOf(name):
    return "railways:track_" + name


def blockOf(name):
    return "railways:track_%s_block" % name


def incompleteOf(name):
    return "railways:track_incomplete_" + name


def textureGroupOf(name):
    for group, names in TEXTURE_GROUPS:
        if name in names:
            return group, names.index(name)
    return name, None


def visualEntityOf(name):
    return "railways:track_visual_" + textureGroupOf(name)[0]


def curveEntityOf(name):
    return "railways:track_curve_" + textureGroupOf(name)[0]


def registerTracks(ctx):
    from ..CreateSDK.TrackMaterialFamily import addMaterial, addTrackType, isGirdable, signalLiftOf, textureIndexOf

    def add(name, **options):
        if textureIndexOf:
            options["textureIndex"] = textureGroupOf(name)[1]
        addMaterial(materialOf(name), blockOf(name), itemOf(name), visualEntityOf(name), curveEntityOf(name), **options)

    for trackType, gauge, curveScale, universal in TRACK_TYPES:
        options = {"outline": OUTLINES[trackType]} if trackType in OUTLINES else {}
        addTrackType(trackType, gauge, curveScale, universal=universal, **options)
    for name in MATERIALS:
        add(name)
    add(PHANTOM, trackType=UNIVERSAL_TRACK, revealedBy=(itemOf(PHANTOM),))
    for name in GAUGE_MATERIALS:
        add(name, trackType=trackTypeOf(name))
    options = {}
    if signalLiftOf:
        options["signalLift"] = MONORAIL_SIGNAL_LIFT
    if isGirdable:
        options["girdable"] = False
    addTrackType(MONORAIL_TRACK, MONORAIL_GAUGE, 1.0, universal=False, overlayLift=MONORAIL_OVERLAY_LIFT,
                 outline=MONORAIL_OUTLINE, **options)
    add(MONORAIL, trackType=MONORAIL_TRACK)
