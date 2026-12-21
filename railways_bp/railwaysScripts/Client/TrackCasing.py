# -*- coding: utf-8 -*-

import math

from ..CreateSDK.ClientInteractions import isShifting, registerBlockUseInterceptor
from ..CreateSDK.TrackCasing import ANDESITE, isTrackBlock, trackTypeOf
from ..CreateSDK.TrackCasingClient import (BASE_ORDER, RAIL_OFFSET, STATE_BASE, STATE_ROT, addCasingListener,
                                           addCurveUseHandler, bakeSegments, casingItems, casingOf, cellEntry,
                                           curveCasingOf, curveRecord, decodeShape, directionToYawPitchRoll, gaugeOf,
                                           makeCurve, sampleBoundaries, swingHand)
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
_registered = set()


def registerTrackCasingClient(ctx):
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
    held = _held()
    if held:
        return TrackCasing.isCasingBlock(held) and not isShifting()
    key = "%d,%d,%d" % (int(args.get("x", 0)), int(args.get("y", 0)), int(args.get("z", 0)))
    return casingOf(key) is not None


def _useOnCurve(key, segment):
    held = _held()
    if held and not TrackCasing.isCasingBlock(held):
        return False
    if not held and curveCasingOf(key) is None:
        return False
    record = curveRecord(key)
    if record is None or TrackCasing.gaugeOfType(trackTypeOf(record.get("m") or ANDESITE)) is None:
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


def cellLook(entry, value):
    if not entry or len(entry) < 2 or not 0 <= int(entry[0]) < len(BASE_ORDER):
        return None
    shape = decodeShape({STATE_BASE: BASE_ORDER[int(entry[0])], STATE_ROT: int(entry[1])})
    gauge = TrackCasing.gaugeOfType(trackTypeOf(entry[2] if len(entry) > 2 else ANDESITE))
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
    gauge = TrackCasing.gaugeOfType(trackTypeOf(material))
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
        for index, seg in enumerate(bakeSegments(curve, origin, RAIL_OFFSET + gaugeOf(material))):
            if index % 2:
                continue
            direction = seg["dirTie"]
            _, pitch, roll = directionToYawPitchRoll(direction, seg["faceNormal"])
            yaw = math.degrees(math.atan2(direction[0], -direction[2]))
            mid = seg["mid"]
            stretch = max(1.0, (seg["lenL"] + seg["lenR"]) / 2.0 * 2.1)
            tiles.append(((mid[0], mid[1] + drop, mid[2]), (pitch, yaw, roll), stretch))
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
        _tick()
        return
    if event == "remove":
        (_destroyCell if kind == "cell" else _destroyCurve)(key)
        return
    player = _player()
    if kind == "cell":
        if _near(_parse(key), player, SPAWN_R):
            _spawnCell(key, value)
        else:
            _destroyCell(key)
        return
    record = curveRecord(key)
    if record and _near(_curveMid(record), player, SPAWN_R):
        _spawnCurve(key, value)
    else:
        _destroyCurve(key)


def _tick():
    player = _player()
    if player is None:
        return
    cells, curves = casingItems()
    for key, value in cells:
        center = _parse(key)
        if key not in _cells and _near(center, player, SPAWN_R):
            _spawnCell(key, value)
        elif key in _cells and not _near(center, player, DESPAWN_R):
            _destroyCell(key)
    for key, value in curves:
        record = curveRecord(key)
        if record is None:
            _destroyCurve(key)
            continue
        mid = _curveMid(record)
        if key not in _curves and _near(mid, player, SPAWN_R):
            _spawnCurve(key, value)
        elif key in _curves and not _near(mid, player, DESPAWN_R):
            _destroyCurve(key)
