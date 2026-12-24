# -*- coding: utf-8 -*-

from ..CreateSDK.AssistRules import register as registerAssist
from ..CreateSDK.GhostLooks import register as registerGhost
from ..CreateSDK.Girders import defaultStates as girderDefaultStates
from . import Semaphores


def registerSemaphoreAssists(ctx):
    if not registerAssist:
        return
    sem = Semaphores.SEMAPHORE
    registerAssist(sem, (sem,), Semaphores.POLES | frozenset((sem,)), semaphoreAssist, whileSneaking=True)
    registerAssist(sem + "_pole", Semaphores.POLE_ITEMS, (sem,), poleAssist)
    registerGhost(sem, Semaphores.GHOST_STATES)
    for index, fence in enumerate(Semaphores.GHOST_FENCES):
        registerGhost(fence, entity=Semaphores.GHOST_FENCE_ENTITY, first=index)


def _simplified(click):
    if click.onServer:
        from ..Server.Configs import option

        return bool(option("simplifiedPlacement"))
    from ..Client.Semaphores import simplifiedPlacement

    return simplifiedPlacement()


def _onSide(click):
    return click.face in (2, 3, 4, 5)


def _above(click):
    return float(click.hit[1]) >= 0.5


def _fenceSides(click):
    x, y, z = click.pos
    names = {}

    def nameAt(dx, dz):
        if (dx, dz) not in names:
            names[dx, dz] = click.read((x + dx, y, z + dz))[0]
        return names[dx, dz]

    def sidesAt(dx, dz):
        name = nameAt(dx, dz)
        if name not in Semaphores.FENCES:
            return None
        return [side for side, (stepX, stepZ) in sorted(Semaphores.STEP.items())
                if Semaphores.fencesConnect(name, nameAt(dx + stepX, dz + stepZ))]

    return sidesAt


def _facedSide(click, look):
    if _onSide(click):
        return int(click.face)
    if click.face == 1 and click.name in Semaphores.FENCES:
        return Semaphores.colliderSide(click.hit, look, _fenceSides(click))
    return None


def semaphoreAssist(click):
    look = click.look()
    face = _facedSide(click, look) if look is not None else None
    if face is None:
        return None
    above = _above(click)
    target = Semaphores.helperTarget(click.pos, above, click.replaceable)
    if target is None:
        return None
    return target, Semaphores.SEMAPHORE, Semaphores.helperStates(face, float(look[1]), above, above or _simplified(click))


def poleAssist(click):
    target = Semaphores.helperTarget(click.pos, _above(click), click.replaceable) if _onSide(click) else None
    if target is None:
        return None
    return target, click.item, {} if click.item in Semaphores.FENCES else dict(girderDefaultStates())
