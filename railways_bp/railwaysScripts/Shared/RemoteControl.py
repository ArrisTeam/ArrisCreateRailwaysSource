# -*- coding: utf-8 -*-

import math

NAMESPACE = "railways"
FREQUENCIES_KEY = NAMESPACE + ":frequencies"
LINK_ITEM = "create:redstone_link"
CONTROLLER_ITEM = "create:linked_controller"
AIR = "minecraft:air"
FORWARD, BACKWARD, LEFT, RIGHT, JUMP, SNEAK = range(6)
KEYS = 6
WALK_SPEED = 1.25
MOVEMENT_SPEED = 0.25
GROUND_FRICTION = 0.6 * 0.91
WALK_REACH = 2.0
MOVE_EPSILON_SQ = 0.01
STEP_HEIGHT = 0.5
MAX_TURN = 90.0
JUMP_REACH_SQ = 1.0
MAX_STRENGTH = 15.0
CLIMB_STEP = (0.2 - 0.08) * 0.98
CLIMB_LIMIT = 0.15

EQUIP, UNEQUIP, COPY = "equip", "unequip", "copy"


def isEmpty(itemName):
    return not itemName or itemName == AIR


def interaction(job, itemName, shifting, holdingSchedules, operatorJob, remoteJob):
    if isEmpty(itemName) and holdingSchedules:
        return None
    if job == operatorJob and itemName == LINK_ITEM:
        return EQUIP
    if job == remoteJob:
        if shifting and isEmpty(itemName):
            return UNEQUIP
        if itemName == CONTROLLER_ITEM:
            return COPY
    return None


def pressed(received):
    return {key for key in range(KEYS) if received[key] > 0}


def throttle(received):
    return received[FORWARD] - received[BACKWARD]


def trainKeys(received, hasReverse):
    keys = pressed(received)
    honk = SNEAK in keys
    keys.discard(SNEAK)
    keys.discard(FORWARD)
    keys.discard(BACKWARD)
    power = throttle(received)
    if power > 0:
        keys.add(FORWARD)
    elif power < 0:
        keys.add(BACKWARD)
    reverse = hasReverse and BACKWARD in keys
    if reverse:
        keys.discard(BACKWARD)
        keys.add(FORWARD)
    return keys, reverse, honk


def throttleFactor(received):
    return min(abs(throttle(received)) / MAX_STRENGTH, 1.0)


def walkTarget(received):
    x = received[RIGHT] - received[LEFT]
    y = received[JUMP] - received[SNEAK]
    z = received[BACKWARD] - received[FORWARD]
    axes = [abs(value) for value in (x, y, z) if value != 0]
    strength = float(sum(axes)) / len(axes) if axes else 0.0
    return (x / MAX_STRENGTH, max(0, y) / MAX_STRENGTH, z / MAX_STRENGTH), strength


def walking(direction):
    return sum(value * value for value in direction) > MOVE_EPSILON_SQ


def walkGoal(foot, direction):
    return tuple(foot[i] + direction[i] * WALK_REACH for i in range(3))


def targetYaw(foot, goal):
    return math.degrees(math.atan2(goal[2] - foot[2], goal[0] - foot[0])) - 90.0


def wrapDegrees(value):
    angle = math.fmod(value, 360.0)
    if angle >= 180.0:
        angle -= 360.0
    if angle < -180.0:
        angle += 360.0
    return angle


def rotlerp(source, target, maximum=MAX_TURN):
    result = source + max(-maximum, min(maximum, wrapDegrees(target - source)))
    if result < 0.0:
        result += 360.0
    elif result > 360.0:
        result -= 360.0
    return result


def walkVelocity(yaw, strength):
    s = WALK_SPEED * MOVEMENT_SPEED * strength / MAX_STRENGTH
    step = 0.98 * s * s / (1.0 - GROUND_FRICTION)
    radians = math.radians(yaw)
    return -math.sin(radians) * step, math.cos(radians) * step


def wantsJump(foot, goal, groundY):
    dx, dz = goal[0] - foot[0], goal[2] - foot[2]
    return groundY - foot[1] > STEP_HEIGHT and dx * dx + dz * dz < JUMP_REACH_SQ


def blocked(foot, last):
    if last is None:
        return False
    before, (x, z) = last
    wanted = x * x + z * z
    return wanted > 1e-6 and (foot[0] - before[0]) * x + (foot[2] - before[2]) * z < wanted * 0.5


def climbMotion(step, vertical, pushing):
    x, z = [max(-CLIMB_LIMIT, min(CLIMB_LIMIT, float(value))) for value in step]
    return x, CLIMB_STEP if pushing else max(float(vertical), -CLIMB_LIMIT), z


def controlsOfSeat(seatRel, sides, assemblyFacing, offsetOf, oppositeOf):
    first = second = None
    if sides[0]:
        first = _step(seatRel, offsetOf(oppositeOf(int(assemblyFacing))))
    if sides[1]:
        back = _step(seatRel, offsetOf(int(assemblyFacing)))
        if first is None:
            first = back
        else:
            second = back
    return first, second


def _step(pos, offset):
    return int(pos[0]) + int(offset[0]), int(pos[1]) + int(offset[1]), int(pos[2]) + int(offset[2])


def scheduleRunning(runtime):
    return runtime.getSchedule() is not None and not (runtime.completed or runtime.paused)
