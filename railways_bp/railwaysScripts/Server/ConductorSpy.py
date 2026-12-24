# -*- coding: utf-8 -*-

from ..ArrisKit.Server.WorldFx import playWorldSound
from ..CreateSDK.ConductorSpy import MODE_ANY, MODE_USE, RATE_STREAM, rpcEndpoint
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.ServerInteractions import checkCooldown
from ..CreateSDK.Whistles import _tip, isShifting, playControllerClickSound
from ..QuModLibs.Server import AllowCall, Call, InjectHttpPlayerId, levelId, serverApi
from ..Shared import Conductors, ConductorSpy, ConductorVents, RemoteControl, Whistles
from .Conductors import (_faceOf, firstBlockHit, jobOf, onClimbable, pauseWatching, resumeWatching, setJob, takeHeld,
                         trackedConductors)
from .ConductorVents import teleportConductor
from .EventListen import listenServerEvent
from .HandSwing import swing
from .Whistles import conductorKey

compFactory = serverApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 547
USE_COOLDOWN = 0.25
INPUT_TTL = 40
GROUND_PROBE = 0.05
_sessions = {}
_viewers = {}
_tick = [0]


class _Session(object):

    def __init__(self, conductorId, pitch, yaw):
        self.conductor = conductorId
        self.mask = 0
        self.pitch = ConductorSpy.clampPitch(pitch)
        self.yaw = float(yaw)
        self.heard = _tick[0]
        self.jumpDelay = 0
        self.analog = (0.0, 0.0)
        self.last = None
        self.climbing = False


def registerConductorSpy(ctx):
    listenServerEvent("PlayerDoInteractServerEvent", _onInteract)
    listenServerEvent("ServerItemTryUseEvent", _onTryUse)
    listenServerEvent("ServerItemUseOnEvent", _onItemUseOn)
    listenServerEvent("DelServerPlayerEvent", _onPlayerLeft)
    listenServerEvent("PlayerDieEvent", _onPlayerDied)
    listenServerEvent("DimensionChangeServerEvent", _onDimensionChanged)
    registerSystem("ServerWorld", priority=SYSTEM_PRIORITY)(RailwaysConductorSpySystem)


@rpcEndpoint(modes=MODE_ANY, rate=RATE_STREAM, values=ConductorSpy.validInput, channel=(AllowCall, InjectHttpPlayerId))
def RailwaysSpyInput(playerId, mask, pitch, yaw, left, forward):
    session = _sessions.get(playerId)
    if session is None:
        return
    session.mask = int(mask)
    session.analog = (float(left), float(forward))
    session.pitch = ConductorSpy.clampPitch(pitch)
    session.yaw = float(yaw) % 360.0
    session.heard = _tick[0]


@rpcEndpoint(modes=MODE_USE, channel=(AllowCall, InjectHttpPlayerId))
def RailwaysSpyInteract(playerId):
    interact(playerId)


@rpcEndpoint(modes=MODE_ANY, rate=None, channel=(AllowCall, InjectHttpPlayerId))
def RailwaysSpyStop(playerId):
    stop(playerId, notify=False)


def _carried(playerId):
    return compFactory.CreateItem(playerId).GetPlayerItem(serverApi.GetMinecraftEnum().ItemPosType.CARRIED, 0, True) or {}


def _onInteract(args):
    entityId, playerId = args.get("interactEntityId"), args.get("playerId")
    if not entityId or not playerId or args.get("cancel") or entityId not in trackedConductors():
        return
    if interactEntity(playerId, entityId, (args.get("itemDict") or {}).get("newItemName")):
        args["cancel"] = True


def interactEntity(playerId, entityId, itemName):
    job = jobOf(entityId)
    if itemName == ConductorSpy.LENS:
        return job == Conductors.JOB_SPY and bindLens(playerId, entityId)
    holding = bool(Whistles.readSchedules(compFactory.CreateExtraData(entityId).GetExtraData(Whistles.SCHEDULES_KEY)))
    action = ConductorSpy.interaction(job, itemName, bool(isShifting(playerId)), holding,
                                      Conductors.JOB_REDSTONE_OPERATOR, Conductors.JOB_SPY)
    if action == ConductorSpy.EQUIP:
        takeHeld(playerId)
        setJob(entityId, Conductors.JOB_SPY)
    elif action == ConductorSpy.UNEQUIP:
        viewer = _viewers.get(entityId)
        if viewer is not None:
            stop(viewer)
        compFactory.CreateItem(playerId).SpawnItemToPlayerCarried(
            {"newItemName": ConductorSpy.GOGGLES, "newAuxValue": 0, "count": 1}, playerId)
        setJob(entityId, Conductors.JOB_REDSTONE_OPERATOR)
    return action is not None


def bindLens(playerId, conductorId):
    lens = _heldLens(playerId)
    if lens is None:
        return False
    compFactory.CreateItem(playerId).SpawnItemToPlayerCarried(boundLens(lens, conductorId), playerId)
    _tip(playerId, ConductorSpy.text("set"))
    return True


def boundLens(lens, conductorId):
    foot = compFactory.CreatePos(conductorId).GetFootPos()
    if foot:
        playWorldSound(ConductorSpy.BELL_SOUND, foot, _dimension(conductorId), 0.5, 1.1)
    return ConductorSpy.withBinding(lens, conductorKey(conductorId))


def _heldLens(playerId):
    item = _carried(playerId)
    return item if item.get("newItemName") == ConductorSpy.LENS else None


def _onTryUse(args):
    if (args.get("itemDict") or {}).get("newItemName") != ConductorSpy.LENS:
        return
    args["cancel"] = True
    playerId = args.get("playerId")
    if playerId and checkCooldown(playerId, "railways_remote_lens", USE_COOLDOWN):
        swing(playerId)
        useLens(playerId, _heldLens(playerId))


def _onItemUseOn(args):
    if args.get("ret") or (args.get("itemDict") or {}).get("newItemName") != ConductorSpy.LENS:
        return
    playerId = args.get("entityId")
    lens = _heldLens(playerId) if playerId else None
    if ConductorSpy.bindingOf(lens) is not None \
            and checkCooldown(playerId, "railways_remote_lens", USE_COOLDOWN) and useLens(playerId, lens):
        args["ret"] = True
        swing(playerId)


def useLens(playerId, item):
    key = ConductorSpy.bindingOf(item)
    if key is None:
        return False
    if isShifting(playerId):
        compFactory.CreateItem(playerId).SpawnItemToPlayerCarried(ConductorSpy.cleared(item), playerId)
        foot = compFactory.CreatePos(playerId).GetFootPos()
        if foot:
            playControllerClickSound(tuple(int(v // 1) for v in foot), ConductorSpy.CLICK_PITCH,
                                     dimensionId=_dimension(playerId))
        _tip(playerId, ConductorSpy.text("clear"))
        return True
    conductorId = findConductor(key)
    if conductorId is None or jobOf(conductorId) != Conductors.JOB_SPY:
        return False
    return startViewing(playerId, conductorId)


def findConductor(key):
    for entityId in trackedConductors():
        if conductorKey(entityId, create=False) == key:
            return entityId
    return None


def _dimension(entityId):
    return compFactory.CreateDimension(entityId).GetEntityDimensionId()


def _alive(entityId):
    return bool(entityId) and compFactory.CreateGame(levelId).IsEntityAlive(entityId)


def viewerOf(conductorId):
    return _viewers.get(conductorId)


def possessing(playerId):
    session = _sessions.get(playerId)
    return session.conductor if session is not None else None


def startViewing(playerId, conductorId):
    viewer = _viewers.get(conductorId)
    if viewer is not None and viewer != playerId:
        return False
    if _dimension(playerId) != _dimension(conductorId):
        return False
    current = _sessions.get(playerId)
    if current is not None and current.conductor != conductorId:
        _end(playerId)
    rot = compFactory.CreateRot(conductorId).GetRot() or (0.0, 0.0)
    _sessions[playerId] = _Session(conductorId, rot[0], rot[1])
    _viewers[conductorId] = playerId
    pauseWatching(conductorId)
    Call(playerId, "RailwaysSpyStart", conductorId)
    return True


def _end(playerId):
    session = _sessions.pop(playerId, None)
    if session is None:
        return None
    if _viewers.get(session.conductor) == playerId:
        del _viewers[session.conductor]
    if _alive(session.conductor):
        resumeWatching(session.conductor)
    return session


def stop(playerId, notify=True):
    if _end(playerId) is not None and notify:
        Call(playerId, "RailwaysSpyStop")


def _onPlayerLeft(args):
    stop(args.get("id"), notify=False)


def _onPlayerDied(args):
    stop(args.get("id"))


def _onDimensionChanged(args):
    stop(args.get("playerId"))


class RailwaysConductorSpySystem(System):
    requiredComponents = []

    def update(self, dt=0):
        _tick[0] += 1
        for playerId in list(_sessions):
            session = _sessions.get(playerId)
            if session is None:
                continue
            if not _stillViewing(playerId, session):
                stop(playerId)
                continue
            steer(session)


def _stillViewing(playerId, session):
    conductorId = session.conductor
    return _alive(conductorId) and _alive(playerId) and jobOf(conductorId) == Conductors.JOB_SPY \
        and _dimension(conductorId) == _dimension(playerId)


def steer(session):
    conductorId = session.conductor
    if _tick[0] - session.heard > INPUT_TTL:
        session.mask = 0
        session.analog = (0.0, 0.0)
    compFactory.CreateRot(conductorId).SetRot((session.pitch, session.yaw))
    jumping = ConductorSpy.isDown(session.mask, ConductorSpy.JUMP)
    if not jumping:
        session.jumpDelay = 0
    elif session.jumpDelay > 0:
        session.jumpDelay -= 1
    step = ConductorSpy.walkStep(session.mask, session.yaw, session.analog)
    last, session.last = session.last, None
    walking = step != (0.0, 0.0)
    foot = compFactory.CreatePos(conductorId).GetFootPos() if walking or jumping or session.climbing else None
    if not foot:
        return
    foot, dimensionId = tuple(foot), _dimension(conductorId)
    session.climbing = onClimbable(foot, dimensionId)
    motion = compFactory.CreateActorMotion(conductorId)
    current = motion.GetMotion() or (0.0, 0.0, 0.0)
    if session.climbing:
        velocity = RemoteControl.climbMotion(step if walking else (current[0], current[2]), current[1],
                                             jumping or walking and RemoteControl.blocked(foot, last))
    elif jumping and session.jumpDelay == 0 and not _isAir((foot[0], foot[1] - GROUND_PROBE, foot[2]), dimensionId):
        session.jumpDelay = ConductorSpy.JUMP_DELAY
        velocity = (step[0], ConductorSpy.JUMP_VELOCITY, step[1])
    elif walking:
        velocity = (step[0], current[1], step[1])
    else:
        return
    motion.SetMotion(velocity)
    session.last = (foot, (velocity[0], velocity[2]))


def _isAir(pos, dimensionId):
    cell = tuple(int(v // 1) for v in pos)
    return (compFactory.CreateBlockInfo(levelId).GetBlockNew(cell, dimensionId) or {}).get("name") in (None, ConductorSpy.AIR)


def _blockName(pos, dimensionId):
    return (compFactory.CreateBlockInfo(levelId).GetBlockNew(tuple(pos), dimensionId) or {}).get("name")


def interact(playerId):
    session = _sessions.get(playerId)
    if session is None:
        return False
    conductorId = session.conductor
    foot = compFactory.CreatePos(conductorId).GetFootPos()
    if not foot:
        return False
    dimensionId = _dimension(conductorId)
    eye = (foot[0], foot[1] + Conductors.EYE_HEIGHT, foot[2])
    view = Conductors.viewVector(session.pitch, session.yaw)
    end = tuple(eye[i] + view[i] * ConductorSpy.PICK_RANGE for i in range(3))
    hit = firstBlockHit(dimensionId, eye, end)
    if hit is None:
        return False
    target = hit[0]
    name = _blockName(target, dimensionId)
    if not ConductorSpy.canSpyInteract(name) or not Conductors.canReach(target, foot):
        return False
    center = (target[0] + 0.5, target[1] + 0.5, target[2] + 0.5)
    sight = firstBlockHit(dimensionId, eye, center)
    if sight is not None and sight[0] != target:
        return False
    face = _faceOf(sight[1] if sight is not None else hit[1], target)
    if ConductorVents.isVent(name):
        return teleportConductor(conductorId, target, ConductorVents.faceDirection(face))
    return compFactory.CreateGame(levelId).UseItemToPos(dict(Conductors.PRESS_ITEM), dimensionId, tuple(target),
                                                        face) is not None
