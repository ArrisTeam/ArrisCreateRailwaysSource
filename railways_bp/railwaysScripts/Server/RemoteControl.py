# -*- coding: utf-8 -*-

import math

from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.RemoteControl import (MANAGER, add, addSeatItemHandler, buttonItems, decodeSlots, driveRemotely,
                                       encodeSlots, getOffsetForFacing, getOppositeFacing, honk, isShifting,
                                       playersControlling, readSlots, releaseRemote, seatRidersOf, sessionOf)
from ..QuModLibs.Server import levelId, serverApi
from ..Shared import Conductors, RemoteControl, Whistles
from .Conductors import jobOf, onClimbable, setJob, takeHeld, trackedConductors
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 546
JUMP_VELOCITY = 0.42
GROUND_PROBE = 0.05
_NO_RIDE = "-1"
_robots = {}


class _Robot(object):

    def __init__(self, raw):
        self.raw = raw
        self.links = None
        self.cell = None
        self.seat = None
        self.honking = None
        self.last = None
        self.climbing = False


def registerRemoteControl(ctx):
    listenServerEvent("PlayerDoInteractServerEvent", _onInteract)
    addSeatItemHandler(RemoteControl.LINK_ITEM, _onSeatItem)
    addSeatItemHandler(RemoteControl.CONTROLLER_ITEM, _onSeatItem)
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysRemoteControlSystem)


def _onInteract(args):
    entityId, playerId = args.get("interactEntityId"), args.get("playerId")
    if not entityId or not playerId or args.get("cancel") or entityId not in trackedConductors():
        return
    if interact(playerId, entityId, (args.get("itemDict") or {}).get("newItemName")):
        args["cancel"] = True


def _onSeatItem(playerId, train, carriage, seatIndex, riderId):
    return riderId in trackedConductors() and interact(playerId, riderId, _carried(playerId).get("newItemName"))


def _carried(playerId):
    return compFactory.CreateItem(playerId).GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.CARRIED, 0, True) or {}


def interact(playerId, entityId, itemName):
    holding = bool(Whistles.readSchedules(compFactory.CreateExtraData(entityId).GetExtraData(Whistles.SCHEDULES_KEY)))
    action = RemoteControl.interaction(jobOf(entityId), itemName, bool(isShifting(playerId)), holding,
                                       Conductors.JOB_REDSTONE_OPERATOR, Conductors.JOB_REMOTE_CONTROL)
    if action == RemoteControl.EQUIP:
        takeHeld(playerId)
        setJob(entityId, Conductors.JOB_REMOTE_CONTROL)
    elif action == RemoteControl.UNEQUIP:
        compFactory.CreateItem(playerId).SpawnItemToPlayerCarried(
            {"newItemName": RemoteControl.LINK_ITEM, "newAuxValue": 0, "count": 1}, playerId)
        setJob(entityId, Conductors.JOB_REDSTONE_OPERATOR)
        forget(entityId)
    elif action == RemoteControl.COPY:
        copyFrequencies(entityId, _carried(playerId))
    return action is not None


def copyFrequencies(entityId, controller):
    raw = encodeSlots(readSlots(controller))
    compFactory.CreateExtraData(entityId).SetExtraData(RemoteControl.FREQUENCIES_KEY, raw)
    robot = _robots.get(entityId)
    if robot is not None:
        _removeLinks(robot)
        robot.raw = raw


class RailwaysRemoteControlSystem(System):
    requiredComponents = []

    def update(self, dt=0):
        remote = [entityId for entityId in trackedConductors() if jobOf(entityId) == Conductors.JOB_REMOTE_CONTROL]
        for entityId in [entityId for entityId in _robots if entityId not in remote]:
            forget(entityId)
        for entityId in remote:
            robot = _robots.get(entityId)
            if robot is None:
                robot = _robots[entityId] = _Robot(
                    compFactory.CreateExtraData(entityId).GetExtraData(RemoteControl.FREQUENCIES_KEY) or None)
            tickRobot(entityId, robot)


def forget(entityId):
    robot = _robots.pop(entityId, None)
    releaseRemote(entityId)
    if robot is not None:
        _removeLinks(robot)
        _stopHonk(robot)


def tickRobot(entityId, robot):
    if robot.raw is None:
        return
    foot = compFactory.CreatePos(entityId).GetFootPos()
    if not foot:
        return
    dimensionId = compFactory.CreateDimension(entityId).GetEntityDimensionId()
    _settleLinks(robot, foot, dimensionId)
    received = [link.received if link is not None else 0 for link in robot.links]
    seatId = compFactory.CreateRide(entityId).GetEntityRider()
    if seatId and seatId != _NO_RIDE:
        if not drive(entityId, robot, seatId, received):
            _stopHonk(robot)
        return
    robot.seat = None
    releaseRemote(entityId)
    _stopHonk(robot)
    walk(entityId, robot, tuple(foot), dimensionId, received)


def _settleLinks(robot, foot, dimensionId):
    cell = (dimensionId, (int(math.floor(foot[0])), int(math.floor(foot[1])), int(math.floor(foot[2]))))
    if robot.links is None:
        slots = decodeSlots(robot.raw)
        robot.links = [add(True, first, last, cell[1], dimensionId) if first or last else None
                       for first, last in (buttonItems(slots, key) for key in range(RemoteControl.KEYS))]
    elif cell != robot.cell:
        for link in robot.links:
            if link is not None:
                link.moveTo(cell[1], dimensionId)
    robot.cell = cell


def _removeLinks(robot):
    for link in robot.links or ():
        if link is not None:
            link.remove()
    robot.links = None
    robot.cell = None


def drive(entityId, robot, seatId, received):
    located = _seatOf(entityId, robot, seatId)
    if located is None:
        return False
    train, carriageIndex, seatIndex = located
    if _playerDriving(train, carriageIndex):
        return False
    contraption = train.carriages[carriageIndex].contraption or {}
    sides = None
    for entry in contraption.get("conductorSeats") or ():
        if int(entry[0]) == seatIndex:
            sides = entry[1]
            break
    seats = contraption.get("seatSnapshots") or []
    if sides is None or seatIndex >= len(seats) or RemoteControl.scheduleRunning(train.runtime):
        return False
    first, second = RemoteControl.controlsOfSeat(seats[seatIndex].get("relPos") or (0, 0, 0), sides,
                                                 contraption.get("assemblyDirection", 3), getOffsetForFacing,
                                                 getOppositeFacing)
    if first is None:
        return False
    keys, reverse, honking = RemoteControl.trainKeys(received, second is not None)
    if keys:
        driveRemotely(entityId, train, carriageIndex, second if reverse else first, keys,
                      RemoteControl.throttleFactor(received))
    if honking:
        if robot.honking not in (None, train.id):
            _stopHonk(robot)
        honk(train, True)
        robot.honking = train.id
    else:
        _stopHonk(robot)
    return True


def _seatOf(entityId, robot, seatId):
    cached = robot.seat
    if cached is not None and cached[0] == seatId:
        if cached[1] is None:
            return None
        train = MANAGER.trains.get(cached[1])
        if train is not None and cached[2] < len(train.carriages) \
                and (seatRidersOf(train.carriages[cached[2]]) or {}).get(cached[3]) == entityId:
            return train, cached[2], cached[3]
    robot.seat = (seatId, None, None, None)
    for train in list(MANAGER.trains.values()):
        for index, carriage in enumerate(train.carriages):
            for seatIndex, riderId in (seatRidersOf(carriage) or {}).items():
                if riderId == entityId:
                    robot.seat = (seatId, train.id, index, seatIndex)
                    return train, index, seatIndex
    return None


def _playerDriving(train, carriageIndex):
    for playerId in playersControlling(train.id):
        session = sessionOf(playerId)
        if session is not None and session.carriageIndex == carriageIndex:
            return True
    return False


def _stopHonk(robot):
    if robot.honking is None:
        return
    train = MANAGER.trains.get(robot.honking)
    robot.honking = None
    if train is not None:
        honk(train, False)


def walk(entityId, robot, foot, dimensionId, received):
    last, robot.last = robot.last, None
    direction, strength = RemoteControl.walkTarget(received)
    walking = RemoteControl.walking(direction)
    if not walking and not robot.climbing:
        return
    motion = compFactory.CreateActorMotion(entityId)
    current = motion.GetMotion() or (0.0, 0.0, 0.0)
    robot.climbing = onClimbable(foot, dimensionId)
    if not walking:
        if robot.climbing:
            motion.SetMotion(RemoteControl.climbMotion((current[0], current[2]), current[1], False))
        return
    goal = RemoteControl.walkGoal(foot, direction)
    rot = compFactory.CreateRot(entityId)
    yaw = RemoteControl.rotlerp((rot.GetRot() or (0.0, 0.0))[1], RemoteControl.targetYaw(foot, goal))
    step = RemoteControl.walkVelocity(yaw, strength)
    jump = RemoteControl.wantsJump(foot, goal, _groundY(goal, dimensionId))
    if robot.climbing:
        velocity = RemoteControl.climbMotion(step, current[1], jump or RemoteControl.blocked(foot, last))
    else:
        jump = jump and not _isAir((foot[0], foot[1] - GROUND_PROBE, foot[2]), dimensionId)
        velocity = (step[0], JUMP_VELOCITY if jump else current[1], step[1])
    motion.SetMotion(velocity)
    rot.SetRot((0.0, yaw))
    robot.last = (foot, (velocity[0], velocity[2]))


def _groundY(goal, dimensionId):
    cell = int(math.floor(goal[1]))
    return goal[1] if _isAir((goal[0], cell - 1, goal[2]), dimensionId) else float(cell)


def _isAir(pos, dimensionId):
    cell = tuple(int(math.floor(value)) for value in pos)
    return (compFactory.CreateBlockInfo(levelId).GetBlockNew(cell, dimensionId) or {}).get("name") in (None, RemoteControl.AIR)

