# -*- coding: utf-8 -*-

from ..CreateSDK.Handcars import MANAGER, hasTag
from ..CreateSDK.TrackCouplers import splitTrain
from ..CreateSDK.TrainPicking import forwardFromYawPitch, initialYawOf, lookDirection, poseOf, rayHitsBlock
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Commands, Configs, Handcars, Palettes
from .Configs import option, setOption
from .EventListen import listenServerEvent
from .Repainting import _target

compFactory = serverApi.GetEngineCompFactory()
CARRIAGE_EXTENT = 64.0


def registerCommands(ctx):
    listenServerEvent("CustomCommandTriggerServerEvent", _onCommand)


def _reply(event, message, failed=False):
    event["return_msg_key"] = str(message)
    if failed:
        event["return_failed"] = True


def _onCommand(event):
    if (event or {}).get("command") not in Commands.COMMANDS:
        return
    params = Commands.values(event.get("args"))
    origin = event.get("origin") or {}
    sub = params[0] if params else None
    handler = _HANDLERS.get(sub)
    if handler is None:
        _reply(event, Commands.text("unknown"), True)
        return
    message, failed = handler(params[1:], origin)
    _reply(event, message, failed)


def _trainName(train):
    name = getattr(train, "name", "")
    return Commands.plain(name) if name is not None else ""


def trainsNamed(name):
    return [train for train in list(MANAGER.trains.values()) if _trainName(train) == name]


def trainUuid(params, origin):
    name = params[0] if params else ""
    found = trainsNamed(name)
    if not found:
        return Commands.text("train_uuid.missing", name), True
    return Commands.text("train_uuid.success", name, str(found[0].id), len(found)), False


def _cellsOf(carriage):
    contraption = carriage.contraption or {}
    for snap in list(contraption.get("blockSnapshots") or ()) + list(contraption.get("actorSnapshots") or ()):
        if snap.get("relPos") is not None:
            yield snap["relPos"]


def carriageHit(carriage, eye, look, reach):
    pose = poseOf(carriage)
    if pose is None:
        return None
    pivot, angle, pitch = pose
    if sum((eye[i] - pivot[i]) ** 2 for i in range(3)) > (reach + CARRIAGE_EXTENT) ** 2:
        return None
    initialYaw = initialYawOf(carriage)
    before = forwardFromYawPitch(initialYaw, 0.0)
    now = forwardFromYawPitch(initialYaw - angle, pitch)
    best = None
    for cell in _cellsOf(carriage):
        hit = rayHitsBlock(eye, look, pivot, before, now, cell, reach if best is None else best)
        if hit is not None and (best is None or hit < best):
            best = hit
    return best


def _ownerName(train):
    owner = getattr(train, "owner", None)
    if not owner or owner not in (serverApi.GetPlayerList() or ()):
        return Commands.text("identify.no_owner")
    return Commands.plain(compFactory.CreateName(owner).GetName() or "") or Commands.text("identify.no_owner")


def identifyTrain(params, origin):
    playerId = (origin or {}).get("entityId")
    if not playerId:
        return Commands.text("player_only"), True
    eye, rot = compFactory.CreatePos(playerId).GetPos(), compFactory.CreateRot(playerId).GetRot()
    dimensionId = compFactory.CreateDimension(playerId).GetEntityDimensionId()
    best = ()
    if eye and rot:
        look = lookDirection(float(rot[0]), float(rot[1]))
        for train in list(MANAGER.trains.values()):
            for carriage in train.carriages:
                if int(carriage.dimension) != dimensionId:
                    continue
                hit = carriageHit(carriage, eye, look, Commands.IDENTIFY_REACH)
                if hit is not None and (not best or hit < best[0]):
                    best = (hit, train)
    if not best:
        return Commands.text("identify.missing"), True
    return Commands.text("identify.success", _trainName(best[1]), str(best[1].id), _ownerName(best[1])), False


def _findTrain(key):
    train = MANAGER.trains.get(key)
    if train is not None:
        return train
    named = trainsNamed(key)
    return named[0] if named else None


def splitTrainCommand(params, origin):
    key = params[0] if params else ""
    count = Commands.positiveCount(params[1] if len(params) > 1 else None)
    if count is None:
        return Commands.text("split.too_short"), True
    train = _findTrain(key)
    if train is None:
        return Commands.text("split.none"), True
    if hasTag(train, Handcars.TAG):
        return Commands.text("split.failed", Commands.text("split.handcar")), True
    if len(train.carriages) <= count:
        return Commands.text("split.failed", Commands.text("split.too_short")), True
    if splitTrain(train, count) is train:
        return Commands.text("split.failed", Commands.text("split.not_loaded")), True
    return Commands.text("split.success", _trainName(train)), False


def _area(params):
    first = Commands.cellOf(params[0] if params else None)
    second = Commands.cellOf(params[1] if len(params) > 1 else None)
    if first is None or second is None:
        return None, Commands.text("fill.bad_pos")
    color = params[2] if len(params) > 2 else None
    if not Commands.isColor(color):
        return None, Commands.text("fill.bad_color", color)
    replace = params[3] if len(params) > 3 else None
    only = params[4] if len(params) > 4 and replace == Commands.REPLACE else None
    if replace == Commands.REPLACE and only is None:
        return None, Commands.text("fill.need_color")
    if only is not None and not Commands.isColor(only):
        return None, Commands.text("fill.bad_color", only)
    low, high, volume = Commands.region(first, second)
    if volume > Commands.MAX_VOLUME:
        return None, Commands.text("fill.toobig", Commands.MAX_VOLUME, volume)
    return (low, high, color, only), None


def _blockName(pos, dimensionId):
    return (compFactory.CreateBlockInfo(levelId).GetBlockNew(pos, dimensionId) or {}).get("name")


def fillPaint(params, origin):
    area, problem = _area(params)
    if area is None:
        return problem, True
    low, high, color, only = area
    dimensionId = int(origin.get("dimension", 0) or 0)
    count = 0
    for pos in Commands.cells(low, high):
        name = _blockName(pos, dimensionId)
        if not name or name == "minecraft:air":
            continue
        target = _target(pos, dimensionId, name)
        if target is None:
            continue
        current = Commands.colorOf(target[1])
        if only is not None and current != only:
            continue
        newName = Palettes.paintedName(target[1], color)
        if newName is None or not target[2](newName):
            continue
        count += 1
    if count == 0:
        return Commands.text("fill.failed"), True
    return Commands.text("fill.success", count), False


def countPaint(params, origin):
    area, problem = _area(params[:3])
    if area is None:
        return problem, True
    low, high, color, _only = area
    dimensionId = int(origin.get("dimension", 0) or 0)
    count = 0
    for pos in Commands.cells(low, high):
        name = _blockName(pos, dimensionId)
        if not name or name == "minecraft:air":
            continue
        target = _target(pos, dimensionId, name)
        if target is not None and Commands.colorOf(target[1]) == color:
            count += 1
    return Commands.text("count.success", count), False


def _line(key):
    kind, default, _bounds, desc = Configs.OPTIONS[key]
    return Configs.text("line", key, Configs.show(option(key)), Configs.show(default), desc)


def configCommand(params, origin):
    name = params[0] if params else None
    if not name:
        return "\n".join([Configs.text("list")] + [_line(key) for key in Configs.OPTIONS]), False
    key = Configs.keyOf(name)
    if key is None:
        return Configs.text("unknown", name), True
    word = params[1] if len(params) > 1 else None
    if word is None or str(word).strip() == "":
        return _line(key), False
    if str(word).strip().lower() == Configs.RESET:
        if not setOption(key, None):
            return Configs.text("not_saved", key), True
        return Configs.text("reset", key, Configs.show(Configs.default(key))), False
    value, error = Configs.commandValue(key, word, params[2] if len(params) > 2 else None)
    if error is not None:
        return error, True
    if not setOption(key, value):
        return Configs.text("not_saved", key), True
    return Configs.text("set", key, Configs.show(value)), False


_HANDLERS = {
    Commands.CONFIG: configCommand,
    Commands.TRAIN_UUID: trainUuid,
    Commands.IDENTIFY_TRAIN: identifyTrain,
    Commands.SPLIT_TRAIN: splitTrainCommand,
    Commands.FILL_PAINT: fillPaint,
    Commands.COUNT_PAINT: countPaint,
}


def addHandler(sub, handler):
    _HANDLERS[sub] = handler
