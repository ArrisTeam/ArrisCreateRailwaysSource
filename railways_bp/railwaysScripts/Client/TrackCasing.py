# -*- coding: utf-8 -*-

import math

from ..CreateSDK.ClientInteractions import isShifting, registerBlockUseInterceptor
from ..CreateSDK.TrackCasing import ANDESITE, isTrackBlock, trackTypeOf
from ..CreateSDK.TrackCasingClient import (BASE_ORDER, RAIL_OFFSET, STATE_BASE, STATE_ROT, addCasingListener,
                                           addCurveUseHandler, addOverlayOffset, bakeSegments, casingItems, casingOf,
                                           cellEntry, curveCasingOf, curveRecord, decodeShape,
                                           directionToYawPitchRoll, gaugeOf, makeCurve, sampleBoundaries, swingHand)
from ..QuModLibs.Client import Call, clientApi
from ..QuModLibs.Systems.Loader.Client import LoaderSystem
from ..Shared import TrackCasing

compFactory = clientApi.GetEngineCompFactory()
CASING = "railways:track_casing"
TILES = "railways:track_casing_tiles"
SPAWN_R = 64.0
DESPAWN_R = 96.0
SLOTS = 16
TILE_VARIANTS = tuple("%s_%s%s" % (kind, "thick" if thick else "flat", "_" + gauge if gauge else "")
                      for kind, thick, gauge in (("grid", False, None), ("grid", True, None)) + tuple(
                          ("seg", thick, gauge) for gauge in (TrackCasing.STANDARD, TrackCasing.NARROW, TrackCasing.WIDE)
                          for thick in (False, True)))
_cells = {}
_curves = {}
BUCKET = 32
_index = {}
_bucketOf = {}
_registered = set()


def registerTrackCasingClient(ctx):
    if ctx.hasCapability("replaceable_blocks"):
        ctx.ext.registerReplaceableBlock(TrackCasing.COLLISION)
    if addOverlayOffset:
        addOverlayOffset(overlayOffset)
    registerBlockUseInterceptor(_claims)
    addCurveUseHandler(_useOnCurve)
    addCasingListener(_onCasing)
    compFactory.CreateGame(clientApi.GetLevelId()).AddRepeatedTimer(1.0, _tick)


def _held():
    item = compFactory.CreateItem(clientApi.GetLocalPlayerId()).GetCarriedItem() or {}
    return (item.get("newItemName") or "") if item.get("count", 0) > 0 else ""


def _claims(args):
    if not isTrackBlock(args.get("blockName") or ""):
        return False
    key = "%d,%d,%d" % (int(args.get("x", 0)), int(args.get("y", 0)), int(args.get("z", 0)))
    entry, held = cellEntry(key), _held()
    if not entry or _gauge(entry[2] if len(entry) > 2 else ANDESITE) is None:
        return False
    if held:
        return len(entry) <= 3 and TrackCasing.isCasingBlock(held) and not isShifting()
    return casingOf(key) is not None


def _useOnCurve(key, segment):
    held = _held()
    if held and not TrackCasing.isCasingBlock(held):
        return False
    if not held and curveCasingOf(key) is None:
        return False
    record = curveRecord(key)
    if record is None or _gauge(record.get("m") or ANDESITE) is None:
        return False
    Call("RailwaysReqCurveCasing", key)
    swingHand()
    return True


def _player():
    pos = compFactory.CreatePos(clientApi.GetLocalPlayerId()).GetFootPos()
    return pos if pos else None


def _parse(key):
    x, y, z = key.split(",")
    return int(x), int(y), int(z)


def _near(center, player, radius):
    return player is not None and (center[0] - player[0]) ** 2 + (center[2] - player[2]) ** 2 <= radius * radius


def _curveMid(record):
    p1, p2 = record["p"][0], record["p"][1]
    return [(p1[i] + p2[i]) / 2.0 + 0.5 for i in range(3)]


def _spawn(entityType, pos, variables):
    system = LoaderSystem.getSystem()
    eid = system.CreateClientEntityByTypeStr(entityType, tuple(pos), (0.0, 0.0))
    if not eid:
        return None
    model = compFactory.CreateModel(eid)
    if model:
        model.SetEntityShadowShow(False)
    query = compFactory.CreateQueryVariable(eid)
    for name, value in variables:
        if name not in _registered:
            _registered.add(name)
            query.Register(name, 0.0)
        query.Set(name, float(value))
    return eid


def _destroy(eid):
    LoaderSystem.getSystem().DestroyClientEntity(eid)


def _gauge(material):
    return TrackCasing.gaugeOfType(trackTypeOf(material))


def _drawnGauge(material, block):
    gauge = _gauge(material)
    return TrackCasing.STANDARD if gauge is None and block == TrackCasing.SNOW else gauge


def _shapeOf(entry):
    if not entry or len(entry) < 2 or not 0 <= int(entry[0]) < len(BASE_ORDER):
        return None
    return decodeShape({STATE_BASE: BASE_ORDER[int(entry[0])], STATE_ROT: int(entry[1])})


def cellLook(entry, value):
    shape = _shapeOf(entry)
    if not shape:
        return None
    gauge = _drawnGauge(entry[2] if len(entry) > 2 else ANDESITE, value[0])
    geometry = TrackCasing.geometryIndex(shape, gauge, bool(value[1])) if shape and gauge else None
    texture = TrackCasing.textureIndex(value[0])
    if geometry is None or texture is None:
        return None
    return geometry, texture


def _spawnCell(key, value):
    _destroyCell(key)
    look = cellLook(cellEntry(key), value)
    if look is None:
        return
    x, y, z = _parse(key)
    eid = _spawn(CASING, (x + 0.5, y, z + 0.5), (("query.mod.casing_geo", look[0]), ("query.mod.casing_tex", look[1])))
    if eid:
        _cells[key] = eid


def _destroyCell(key):
    eid = _cells.pop(key, None)
    if eid:
        _destroy(eid)


def curveTiles(record, value):
    material = record.get("m") or ANDESITE
    gauge = _drawnGauge(material, value[0])
    if gauge is None:
        return None
    curve = makeCurve(record["s"][0], record["a"][0], record["n"][0], record["s"][1], record["a"][1], record["n"][1])
    heightDiff = abs(record["p"][0][1] - record["p"][1][1])
    thick = TrackCasing.tileThick(heightDiff)
    drop = TrackCasing.shiftDownOf(bool(value[1]), heightDiff)
    origin = (0.0, 0.0, 0.0)
    if TrackCasing.useGrid(heightDiff, curve["length"]):
        points = sampleBoundaries(curve, origin)
        columns = TrackCasing.gridColumns([(point["pos"], point["normal"]) for point in points], gauge)
        tiles = [((x + 0.5, y + drop, z + 0.5), (0.0, 0.0, 0.0), 1.0) for x, y, z in columns]
        variant = "grid_%s" % ("thick" if thick else "flat")
    else:
        tiles = []
        points = sampleBoundaries(curve, origin)
        for index, seg in enumerate(bakeSegments(curve, origin, RAIL_OFFSET + gaugeOf(material))):
            if index % 2:
                continue
            direction = seg["dirTie"]
            _, pitch, roll = directionToYawPitchRoll(direction, seg["faceNormal"])
            yaw = math.degrees(math.atan2(direction[0], -direction[2]))
            stretch = max(1.0, (seg["lenL"] + seg["lenR"]) / 2.0 * 2.1)
            start = points[index]["pos"]
            center = [start[i] + direction[i] * stretch / 2.0 for i in range(3)]
            tiles.append(((center[0], center[1] + drop, center[2]), (pitch, yaw, roll), stretch))
        variant = "seg_%s_%s" % ("thick" if thick else "flat", gauge)
    return TILE_VARIANTS.index(variant), tiles


def _spawnCurve(key, value):
    _destroyCurve(key)
    record = curveRecord(key)
    texture = TrackCasing.textureIndex(value[0])
    looks = curveTiles(record, value) if record and texture is not None else None
    if not looks:
        return
    variant, tiles = looks
    eids = []
    for start in range(0, len(tiles), SLOTS):
        batch = tiles[start:start + SLOTS]
        anchor = batch[0][0]
        variables = [("query.mod.casing_geo", variant), ("query.mod.casing_tex", texture)]
        for slot in range(SLOTS):
            prefix = "query.mod.cc%d" % slot
            if slot < len(batch):
                pos, (rx, ry, rz), stretch = batch[slot]
                variables += [(prefix + "px", (pos[0] - anchor[0]) * 16.0), (prefix + "py", (pos[1] - anchor[1]) * 16.0),
                              (prefix + "pz", -(pos[2] - anchor[2]) * 16.0), (prefix + "rx", rx), (prefix + "ry", ry),
                              (prefix + "rz", rz), (prefix + "s", 1.0), (prefix + "sz", stretch)]
            else:
                variables += [(prefix + "s", 0.0), (prefix + "sz", 1.0)]
        eid = _spawn(TILES, anchor, variables)
        if not eid:
            break
        eids.append(eid)
    else:
        _curves[key] = eids
        return
    for eid in eids:
        _destroy(eid)


def _destroyCurve(key):
    for eid in _curves.pop(key, None) or ():
        _destroy(eid)


def _onCasing(event, kind, key, value):
    if event == "reset":
        for cellKey in list(_cells):
            _destroyCell(cellKey)
        for curveKey in list(_curves):
            _destroyCurve(curveKey)
        _rebuildIndex()
        _tick()
        return
    if event == "remove":
        _forget(kind, key)
        (_destroyCell if kind == "cell" else _destroyCurve)(key)
        return
    center = _note(kind, key)
    if center is not None and _near(center, _player(), SPAWN_R):
        (_spawnCell if kind == "cell" else _spawnCurve)(key, value)
    else:
        (_destroyCell if kind == "cell" else _destroyCurve)(key)


def _centerOf(kind, key):
    if kind == "cell":
        return _parse(key)
    record = curveRecord(key)
    return _curveMid(record) if record else None


def _note(kind, key):
    _forget(kind, key)
    center = _centerOf(kind, key)
    if center is not None:
        bucket = (int(center[0]) // BUCKET, int(center[2]) // BUCKET)
        _index.setdefault(bucket, {})[(kind, key)] = center
        _bucketOf[(kind, key)] = bucket
    return center


def _forget(kind, key):
    bucket = _bucketOf.pop((kind, key), None)
    if bucket is not None:
        del _index[bucket][(kind, key)]
        if not _index[bucket]:
            del _index[bucket]


def _rebuildIndex():
    _index.clear()
    _bucketOf.clear()
    for kind, items in zip(("cell", "curve"), casingItems()):
        for key, _value in items:
            _note(kind, key)


def _tick():
    player = _player()
    if player is None:
        return
    for kind, drawn, destroy in (("cell", _cells, _destroyCell), ("curve", _curves, _destroyCurve)):
        for key in list(drawn):
            center = _centerOf(kind, key)
            if center is None or not _near(center, player, DESPAWN_R):
                destroy(key)
    reach = int(SPAWN_R) // BUCKET + 1
    bx, bz = int(player[0]) // BUCKET, int(player[2]) // BUCKET
    for dx, dz in TrackCasing.grid(reach):
        for (kind, key), center in list(_index.get((bx + dx, bz + dz), {}).items()):
            if key in (_cells if kind == "cell" else _curves) or not _near(center, player, SPAWN_R):
                continue
            value = (casingOf if kind == "cell" else curveCasingOf)(key)
            if value is not None:
                (_spawnCell if kind == "cell" else _spawnCurve)(key, value)


def overlayOffset(kind, key):
    if kind == "cell":
        value, entry = casingOf(key), cellEntry(key)
        if value is None or not entry or _gauge(entry[2] if len(entry) > 2 else ANDESITE) is None:
            return None
        return TrackCasing.overlayShift(_shapeOf(entry) or "", bool(value[1]))
    value, record = curveCasingOf(key), curveRecord(key)
    if value is None or record is None or _gauge(record.get("m") or ANDESITE) is None:
        return None
    return TrackCasing.curveOverlayShift(record["p"][0][1] - record["p"][1][1], bool(value[1]))
