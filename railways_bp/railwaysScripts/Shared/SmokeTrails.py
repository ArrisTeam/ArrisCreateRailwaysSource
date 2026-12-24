# -*- coding: utf-8 -*-

from operator import itemgetter

from .SmokeStacks import smokeColumn


class TrailOptions(tuple):

    __slots__ = ()

    def __new__(cls, percentage, fasterPuffs, steam, style):
        return tuple.__new__(cls, (percentage, fasterPuffs, steam, style))

    percentage = property(itemgetter(0))
    fasterPuffs = property(itemgetter(1))
    steam = property(itemgetter(2))
    style = property(itemgetter(3))

CARTOON = "cartoon"
DEFAULT_OPTIONS = TrailOptions(0.75, True, False, CARTOON)
SPEED_CHASE = 0.4
TRAIN_KINDS = frozenset(("carriage", "translation", "linear"))
LINEAR_KINDS = TRAIN_KINDS | frozenset(("cart",))
STALLED_SPEED = 700.0
WHITE, RED = 0, 14
MIN_PARTICLES, MAX_PARTICLES = 2, 4


def animationSpeed(speed):
    length = speed / 512.0
    if length < 1 / 512.0:
        return 0
    return int(length * 1000 + 100) // 100 * 100


def chanceTarget(speed, stalled=False):
    return (((STALLED_SPEED if stalled else animationSpeed(speed)) + 100) / 800.0) ** 2


class CellSpeed(object):

    SAMPLE_SECONDS = 0.045
    GAP_SECONDS = 0.5
    MAX_STEP = 8.0
    KEEP = 0.8
    STILL = 1e-5 ** 0.5

    def __init__(self):
        self._reset()

    def _reset(self):
        self.last = None
        self.distance = self.span = self.value = 0.0

    def sample(self, center, now, moving):
        if not moving:
            self._reset()
            return 0.0
        if self.last is None:
            self.last = (tuple(center), now)
            return self.value
        before, since = self.last
        seconds = now - since
        if 0.0 <= seconds < self.SAMPLE_SECONDS:
            return self.value
        self.last = (tuple(center), now)
        moved = sum((new - old) ** 2 for new, old in zip(center, before)) ** 0.5
        if not 0.0 < seconds <= self.GAP_SECONDS or moved > self.MAX_STEP * seconds * 20:
            self.distance = self.span = 0.0
            return self.value
        self.distance = self.distance * self.KEEP + moved
        self.span = self.span * self.KEEP + seconds * 20
        step = self.distance / self.span
        self.value = step * 512.0 if step >= self.STILL else 0.0
        return self.value


def pushColumn(color):
    return 1 + color if 0 <= color < 16 else 0


def shouldPuffBeSmall(movementTicks, chance, random):
    if movementTicks < 50:
        return True
    smallChance = 1.0 + (0.33 - 1.0) * (movementTicks - 50) / 50.0 if movementTicks < 100 else 0.33
    speedFactor = 0.3 + 0.7 * max(0.0, min(chance / 2.0, 1.0))
    return random.random() * speedFactor < smallChance


def _modifiers(chance, style=CARTOON):
    maxModifier = minModifier = 0
    if chance > 2:
        maxModifier += int(chance + 0.5) - 1
        minModifier = int(chance + 0.5) - 2 if chance > 3 else 1
    elif chance > 1:
        maxModifier += 1
    if style == CARTOON:
        return minModifier, maxModifier + 2
    return minModifier + 5, maxModifier + 15


def _count(random, minModifier, maxModifier):
    low, high = MIN_PARTICLES + minModifier, MAX_PARTICLES + maxModifier
    return random.randrange(low, high) if high > low else low


class MovingSmoke(object):

    def __init__(self, now):
        self.chance = 0.0
        self.target = None
        self.moveStart = now
        self.stopped = True
        self.nextSmallPuffOffset = 0
        self.pushUntil = 0
        self.speedMultiplier = 0.0

    def _chase(self, target):
        rising = self.target is None or target > self.target
        self.target = target
        step = 0.1 if rising else 0.01
        if self.chance < target:
            self.chance = min(target, self.chance + step)
        else:
            self.chance = max(target, self.chance - step)

    def tick(self, now, speed, kind, color, soul, extraSmoke, random, options=DEFAULT_OPTIONS, stalled=False):
        stopped = speed <= 0
        if stopped != self.stopped:
            if not stopped:
                self.moveStart = now
            self.stopped = stopped
        movementTicks = now - self.moveStart
        self._chase(chanceTarget(speed, stalled))
        chance = self.chance * (1.0 if extraSmoke else 0.5)
        minModifier, maxModifier = _modifiers(chance, options.style)
        target = 5 * (0.5 + maxModifier)
        self.speedMultiplier += max(-SPEED_CHASE, min(SPEED_CHASE, target - self.speedMultiplier))
        out = []
        if options.style != CARTOON:
            if random.random() < chance * options.percentage:
                out.append(("smoke", _count(random, minModifier, maxModifier), self.speedMultiplier))
            return out
        column = smokeColumn(color, soul)
        if color != WHITE:
            if movementTicks == 0:
                out.append(self._push(now, pushColumn(color), random.random() < 0.5, random))
            elif movementTicks == 8:
                out.append(("puff", column, True, False, 3))
            elif movementTicks < 15:
                return out
            else:
                movementTicks -= 15
            if random.random() < chance * options.percentage:
                out.extend(self._puffs(column, movementTicks, chance, random, _count(random, minModifier, maxModifier)))
        if kind not in TRAIN_KINDS:
            return out
        if chance >= 0.25 and options.fasterPuffs:
            interval = int(min(85, max(15, 21.25 / chance)))
            time = now - self.nextSmallPuffOffset
            if time % interval <= 2:
                out.append(("puff", column, True, True, _count(random, minModifier, maxModifier)))
            if time % interval == 3:
                self.nextSmallPuffOffset = random.randint(0, interval // 2)
        interval = int(min(50, max(13, 6.25 / chance))) if chance > 0 else 50
        if (options.steam or color == WHITE) and now % interval <= 3:
            steam = RED if soul else WHITE
            if now >= self.pushUntil:
                out.append(self._push(now, pushColumn(steam), False, random))
            out.extend(self._puffs(smokeColumn(steam, False), movementTicks, chance, random,
                                   _count(random, minModifier, maxModifier)))
        return out

    def _push(self, now, column, small, random):
        self.pushUntil = now + random.randint(15, 25)
        return "push", column, small

    def _puffs(self, column, movementTicks, chance, random, count):
        small = sum(1 for _ in range(count) if shouldPuffBeSmall(movementTicks, chance, random))
        out = []
        if small:
            out.append(("puff", column, True, False, small))
        if count - small:
            out.append(("puff", column, False, False, count - small))
        return out
