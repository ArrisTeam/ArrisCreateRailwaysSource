# -*- coding: utf-8 -*-

from .TrackCasingTextures import BLOCKS, TEXTURES
from .Tracks import MONORAIL_TRACK, NARROW_GAUGE, WIDE_GAUGE

SNOW = "minecraft:snow_layer"
MOSS = "minecraft:moss_carpet"
COLLISION = "railways:casing_collision"
STANDARD, WIDE, NARROW = "standard", "wide", "narrow"
ASCENDING = ("an", "as", "ae", "aw")
_X_LIKE = ("xo", "te", "tw")
_Z_LIKE = ("zo", "tn", "ts")
_CROSS_DIAGONAL = ("cr_pdx", "cr_pdz", "cr_ndx", "cr_ndz")

MODELS = tuple("%s%s" % (base, suffix) for base in ("xo", "zo", "pd", "nd", "cr_o", "an", "as", "ae", "aw")
               for suffix in ("", "_wide", "_narrow"))


def grid(radius):
    return tuple((x, z) for x in range(-radius, radius + 1) for z in range(-radius, radius + 1))


FLAT_LAYOUTS = (
    ("flat_x", ((0, 0), (0, 1), (0, -1))),
    ("flat_x_wide", ((0, 0), (0, -2), (0, -1), (0, 1), (0, 2))),
    ("flat_z", ((0, 0), (1, 0), (-1, 0))),
    ("flat_z_wide", ((0, 0), (-2, 0), (-1, 0), (1, 0), (2, 0))),
    ("pd_flat", ((0, 0), (1, 0), (1, -1), (0, 1), (-1, 1))),
    ("pd_flat_wide", ((0, 0), (1, 0), (1, -1), (2, -1), (0, 1), (-1, 1), (-1, 2))),
    ("nd_flat", ((0, 0), (-1, 0), (-1, -1), (0, 1), (1, 1))),
    ("nd_flat_wide", ((0, 0), (-1, 0), (-1, -1), (-2, -1), (0, 1), (1, 1), (1, 2))),
    ("flat_3x3", grid(1)),
    ("flat_5x5", grid(2)),
    ("flat_cross", ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))),
    ("flat_diamond", ((0, 0), (1, 2), (0, 2), (-1, 2), (2, 1), (1, 1), (0, 1), (-1, 1), (-2, 1), (2, 0), (1, 0), (-1, 0),
                      (-2, 0), (1, -1), (0, -1), (-1, -1), (0, -2))),
)
GEOMETRIES = MODELS + tuple(name for name, _ in FLAT_LAYOUTS)


def _gauged(normal, alt):
    return dict((gauge, (normal[gauge], alt[gauge])) for gauge in (STANDARD, WIDE, NARROW))


SPECS = {}
for _shape in _X_LIKE:
    SPECS[_shape] = _gauged({STANDARD: "xo", WIDE: "xo_wide", NARROW: "xo_narrow"},
                            {STANDARD: "flat_x", WIDE: "flat_x_wide", NARROW: "flat_x"})
for _shape in _Z_LIKE:
    SPECS[_shape] = _gauged({STANDARD: "zo", WIDE: "zo_wide", NARROW: "zo_narrow"},
                            {STANDARD: "flat_z", WIDE: "flat_z_wide", NARROW: "flat_z"})
SPECS["pd"] = _gauged({STANDARD: "pd", WIDE: "pd_wide", NARROW: "pd_narrow"},
                      {STANDARD: "pd_flat", WIDE: "pd_flat_wide", NARROW: "pd_flat"})
SPECS["nd"] = _gauged({STANDARD: "nd", WIDE: "nd_wide", NARROW: "nd_narrow"},
                      {STANDARD: "nd_flat", WIDE: "nd_flat_wide", NARROW: "nd_flat"})
SPECS["cr_o"] = _gauged({STANDARD: "cr_o", WIDE: "cr_o_wide", NARROW: "cr_o_narrow"},
                        {STANDARD: "flat_3x3", WIDE: "flat_5x5", NARROW: "flat_3x3"})
SPECS["cr_d"] = _gauged({STANDARD: "flat_diamond", WIDE: "flat_diamond", NARROW: "flat_cross"},
                        {STANDARD: "flat_3x3", WIDE: "flat_5x5", NARROW: "flat_3x3"})
for _shape in _CROSS_DIAGONAL:
    SPECS[_shape] = _gauged({STANDARD: "flat_3x3", WIDE: "flat_5x5", NARROW: "flat_3x3"},
                            {STANDARD: "flat_3x3", WIDE: "flat_3x3", NARROW: "flat_cross"})
for _shape in ASCENDING:
    _models = {STANDARD: _shape, WIDE: _shape + "_wide", NARROW: _shape + "_narrow"}
    SPECS[_shape] = _gauged(_models, _models)


_TEXTURE_INDEX = dict((name, index) for index, name in enumerate(BLOCKS))


def isCasingBlock(name):
    return name in TEXTURES


def textureIndex(name):
    return _TEXTURE_INDEX.get(name)


def gaugeOfType(trackType):
    if trackType == MONORAIL_TRACK:
        return None
    return WIDE if trackType == WIDE_GAUGE else NARROW if trackType == NARROW_GAUGE else STANDARD


def canAlternate(shape):
    return shape not in ASCENDING


def geometryOf(shape, gauge, alternate):
    spec = SPECS.get(shape)
    if spec is None or gauge not in spec:
        return None
    return spec[gauge][1 if alternate and canAlternate(shape) else 0]


def geometryIndex(shape, gauge, alternate):
    name = geometryOf(shape, gauge, alternate)
    return GEOMETRIES.index(name) if name is not None else None


def _sides(near, far=()):
    return tuple(near) + tuple(far)


_STANDARD_COLLISION = {}
_WIDE_COLLISION = {}
for _shape in _X_LIKE + ("ae", "aw"):
    _STANDARD_COLLISION[_shape] = ((0, 1), (0, -1))
    _WIDE_COLLISION[_shape] = ((0, 2), (0, 1), (0, -1), (0, -2))
for _shape in _Z_LIKE + ("an", "as"):
    _STANDARD_COLLISION[_shape] = ((1, 0), (-1, 0))
    _WIDE_COLLISION[_shape] = ((2, 0), (1, 0), (-1, 0), (-2, 0))
_STANDARD_COLLISION["pd"] = ((1, 0), (1, -1), (0, 1), (-1, 1))
_WIDE_COLLISION["pd"] = ((1, 0), (1, -1), (2, -1), (0, 1), (-1, 1), (-1, 2))
_STANDARD_COLLISION["nd"] = ((-1, 0), (-1, -1), (0, 1), (1, 1))
_WIDE_COLLISION["nd"] = ((-1, 0), (-1, -1), (-2, -1), (0, 1), (1, 1), (1, 2))
_STANDARD_COLLISION["cr_o"] = tuple(offset for offset in grid(1) if offset != (0, 0))
_WIDE_COLLISION["cr_o"] = tuple(offset for offset in grid(2) if offset != (0, 0))


def collisionOffsets(shape, gauge, alternate):
    if alternate and canAlternate(shape):
        return ()
    return (_WIDE_COLLISION if gauge == WIDE else _STANDARD_COLLISION).get(shape, ())


_FLAT_TOPPED = ("cr_d",) + _CROSS_DIAGONAL
_SLOPE_SHIFT = {"an": (0.0, 3.0 / 16.0), "as": (0.0, -3.0 / 16.0), "ae": (-3.0 / 16.0, 0.0), "aw": (3.0 / 16.0, 0.0)}


def overlayShift(shape, alternate):
    if shape not in SPECS:
        return None
    dx, dz = _SLOPE_SHIFT.get(shape, (0.0, 0.0))
    top = 5 if shape in ASCENDING else 3 if alternate or shape in _FLAT_TOPPED else 8
    return dx, (top - 2) / 16.0, dz


def curveOverlayShift(heightDiff, shiftDown):
    if not heightDiff:
        return 0.0, 1.0 / 16.0, 0.0
    return None if shiftDown else (0.0, 4.0 / 16.0, 0.0)


GRID_SLOPE = 4.0 / 30.0
SHIFT_DOWN = 0.25
GRID_DROP = 3.0 / 16.0
SEGMENT_TILES = {
    STANDARD: (0.0, 0.965, -0.965),
    NARROW: (0.0, 1.028, -1.028),
    WIDE: (0.0, 1.012, 2.012, -0.996, -1.996),
}


def gridFactor(gauge):
    return 1.3 + (0.5 if gauge == WIDE else -7.0 / 16.0 if gauge == NARROW else 0.0)


def useGrid(heightDiff, length):
    return length > 0 and float(abs(heightDiff)) / length <= GRID_SLOPE


def tileThick(heightDiff):
    return abs(heightDiff) > 0


def shiftDownOf(shiftDown, heightDiff):
    return -SHIFT_DOWN if shiftDown and abs(heightDiff) > 0 else 0.0


def gridColumns(samples, gauge):
    factor = gridFactor(gauge)
    taken = set()
    out = []
    for pos, normal in samples:
        first = [pos[i] + normal[i] * factor for i in range(3)]
        last = [pos[i] - normal[i] * factor for i in range(3)]
        for step in range(5):
            t = step / 4.0
            point = [first[i] + (last[i] - first[i]) * t for i in range(3)]
            column = (int(_floor(point[0])), int(_floor(point[2])))
            if column in taken:
                continue
            taken.add(column)
            out.append((column[0], point[1] - GRID_DROP, column[1]))
    return out


def _floor(value):
    integer = int(value)
    return integer - 1 if value < integer else integer
