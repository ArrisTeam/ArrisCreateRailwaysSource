# -*- coding: utf-8 -*-

from ..ArrisKit.Server.Cooldown import checkCooldown
from ..ArrisKit.Server.PlayerItems import giveItemToPlayer
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.Handcars import (AXES, MANAGER, MESSAGES, _lookVec, _tip, addControlsBlock, addKind,
                                  controlsWorldCenter, getMaterialAt, getNearestTrackAxis, getShapeAt, hasTag, locate,
                                  playControllerClickSound, playDenySound, playersControlling, spawnTrain,
                                  templateContraption, trackTypeOf)
from ..CreateSDK.ServerInteractions import _registerHandler
from ..CreateSDK.Wrenching import _playWrenchRemoveSound, mayBuild
from ..QuModLibs.Server import levelId, serverApi
from ..QuModLibs.Systems.Loader.Server import LoaderSystem
from ..Shared import Handcars
from .Configs import option
from .EventListen import listenServerEvent
from .HandSwing import swing

compFactory = serverApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 546
PLACE_COOLDOWN = 0.25
NO_TRACK = "invalid"
JUNCTION = "no_junctions"
_CREATIVE = 1
DEPLOYER_PRIORITY = 90
FACE_NORMALS = {0: (0, -1, 0), 1: (0, 1, 0), 2: (0, 0, -1), 3: (0, 0, 1), 4: (-1, 0, 0), 5: (1, 0, 0)}


def registerHandcarsServer(ctx):
    addKind(Handcars.TAG, speedFactor=Handcars.SPEED_FACTOR, turnFactor=Handcars.TURN_FACTOR, approachStations=False,
            couplable=False, onCollision=onCollision)
    addControlsBlock(Handcars.BLOCK, onWrench=pickUp)
    listenServerEvent("ServerItemUseOnEvent", _onItemUseOn)
    _registerHandler(DEPLOYER_PRIORITY, _isDeployerPlace, _deployerPlace, True)
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysHandcarSystem)


def _creative(playerId):
    return compFactory.CreateGame(levelId).GetPlayerGameType(playerId) == _CREATIVE


def _onItemUseOn(args):
    if args.get("ret") or (args.get("itemDict") or {}).get("newItemName") != Handcars.ITEM:
        return
    playerId = args.get("entityId")
    if not playerId or not mayBuild(serverApi, playerId):
        return
    dimensionId = int(args.get("dimensionId", 0) or 0)
    pos = (int(args.get("x", 0)), int(args.get("y", 0)), int(args.get("z", 0)))
    shape = getShapeAt(dimensionId, pos)
    if shape is None:
        return
    args["ret"] = True
    if checkCooldown(playerId, "railways_handcar_place", PLACE_COOLDOWN):
        if _fits(dimensionId, pos):
            swing(playerId)
        place(playerId, dimensionId, pos, shape)


def _fits(dimensionId, pos):
    return Handcars.canPlaceOn(trackTypeOf(getMaterialAt(dimensionId, pos)))


def _isDeployerPlace(ctx):
    return bool(ctx.deployer) and ctx.handItemName == Handcars.ITEM \
        and getShapeAt(ctx.dimensionId, tuple(int(v) for v in ctx.blockPos)) is not None


def _deployerPlace(ctx):
    pos = tuple(int(v) for v in ctx.blockPos)
    normal = FACE_NORMALS.get(int(ctx.clickedFace), (0, 1, 0))
    place(ctx.deployerOwner or ctx.playerId, ctx.dimensionId, pos, getShapeAt(ctx.dimensionId, pos),
          look=(-normal[0], -normal[1], -normal[2]), consume=ctx.deployerConsume)
    return True


def _deny(playerId, feedback, pos, dimensionId, tip=True):
    if tip:
        _tip(playerId, MESSAGES.get(feedback, feedback))
    playDenySound(pos, dimensionId=dimensionId, volume=0.5)


def place(playerId, dimensionId, pos, shape, look=None, consume=None):
    if not _fits(dimensionId, pos):
        return None
    tip = look is None
    if len(AXES[shape]) > 1:
        _deny(playerId, JUNCTION, pos, dimensionId, tip)
        return None
    _axis, front = getNearestTrackAxis(shape, _lookVec(playerId) if look is None else look)
    location = locate(MANAGER, dimensionId, pos, front, None)
    if location is None:
        _deny(playerId, NO_TRACK, pos, dimensionId, tip)
        return None
    train = _spawn(MANAGER, location, pos, playerId)
    if train is None:
        return None
    if consume is not None:
        consume()
    elif not _creative(playerId):
        _shrinkHeld(playerId)
    playControllerClickSound(pos, 1.0, dimensionId=dimensionId)
    return train


def _spawn(manager, location, pos, playerId):
    contraption = templateContraption(Handcars.anchorOf(pos), Handcars.EAST, Handcars.BLOCKS, Handcars.BOXES)
    return spawnTrain(manager, location, Handcars.BLOCK, contraption, playerId, name=Handcars.TITLE,
                      tags=(Handcars.TAG,), bogeyData={"style": Handcars.STYLE})


def bodyTemplate(graphManager, receiver, dimensionId, pos, shape, material, look, playerId):
    """Build on the supplied local graph. The body owns registration and inventory."""
    if not Handcars.canPlaceOn(trackTypeOf(material)):
        return None, NO_TRACK
    if len(AXES[shape]) != 1:
        return None, JUNCTION
    _axis, front = getNearestTrackAxis(shape, look)
    location = locate(graphManager, dimensionId, pos, front, None)
    if location is None:
        return None, NO_TRACK
    train = _spawn(receiver, location, pos, playerId)
    if train is None:
        return None, NO_TRACK
    return train, None


def _shrinkHeld(playerId):
    itemComp = compFactory.CreateItem(playerId)
    slot = itemComp.GetSelectSlotId()
    item = itemComp.GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.INVENTORY, slot)
    if item and item.get("newItemName") == Handcars.ITEM and item.get("count", 0) > 0:
        itemComp.SetInvItemNum(slot, int(item["count"]) - 1)


def _dimensionOf(train):
    return int(getattr(train.carriages[0], "dimension", 0) or 0) if train.carriages else 0


def pickUp(playerId, train, carriage, relPos):
    if train.invalid:
        return
    dimensionId = _dimensionOf(train)
    if not _creative(playerId):
        giveItemToPlayer(playerId, {"newItemName": Handcars.ITEM, "newAuxValue": 0, "count": 1}, dimensionId)
    center = controlsWorldCenter(carriage, relPos)
    if center is not None:
        _playWrenchRemoveSound(tuple(int(v // 1) for v in center), dimensionId=dimensionId)
    train.invalid = True


def onCollision(train, point):
    if not train.invalid:
        train.invalid = True
        # A moving deck owns its child until discard is acknowledged. Its local
        # crash coordinates must never be used to spawn an item on terrain.
        impact = getattr(getattr(train, "env", None), "bodyTemplateImpact", None)
        if impact:
            impact(train, tuple(point))
        else:
            LoaderSystem.getSystem().CreateEngineItemEntity({"newItemName": Handcars.ITEM, "newAuxValue": 0, "count": 1},
                                                            _dimensionOf(train), tuple(point))
    train.awardCrashAdvancements()
    return True


def _carried(playerId):
    item = compFactory.CreateItem(playerId).GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.CARRIED, 0)
    return item.get("newItemName") if item else None


def driverExhaustion(playerId, speed):
    amount = Handcars.exhaustion(speed, _carried(playerId), option("handcarHungerMultiplier"))
    if amount <= 0.0:
        return
    player = compFactory.CreatePlayer(playerId)
    current = player.GetPlayerCurrentExhaustionValue()
    if current is not None:
        player.SetPlayerCurrentExhaustionValue(min(Handcars.EXHAUSTION_CAP, float(current) + amount))


def tickHunger(trains):
    for train in trains:
        if train.invalid or not hasTag(train, Handcars.TAG) or not train.speed:
            continue
        for playerId in playersControlling(train.id):
            driverExhaustion(playerId, train.speed)


class RailwaysHandcarSystem(System):
    requiredComponents = []

    def update(self, dt=0):
        tickHunger(list(MANAGER.trains.values()))
