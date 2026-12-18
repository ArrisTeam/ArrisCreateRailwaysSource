# -*- coding: utf-8 -*-

from ..CreateSDK.NixieSignals import NO_LABEL_TARGETS, OVERRIDE_LINES, addSignalSource, fullText
from ..Shared import Semaphores
from .Semaphores import SIGNAL_TARGETS

NIXIE = Semaphores.NIXIE_BLOCK
NIXIE_COMPONENT = "NixieTubeComponent"
SIGNAL_COMPONENT = "SignalComponent"


def registerNixieSignals(ctx):
    addSignalSource(hasSignalSource, signalOf)
    if overrideLine not in OVERRIDE_LINES:
        OVERRIDE_LINES.append(overrideLine)
    NO_LABEL_TARGETS.add(Semaphores.SEMAPHORE_TARGET_ID)
    SIGNAL_TARGETS.add(NIXIE)


def isSignalTarget(ctx):
    return ctx.targetBlockName() in (NIXIE, Semaphores.SEMAPHORE)


def _overridden(ctx, entity):
    system = ctx.world.getSystem("NixieTubeSystem")
    return system.overriddenState(entity) if system is not None and entity is not None else None


def hasSignalSource(ctx):
    name = ctx.sourceBlockName()
    if name == Semaphores.SIGNAL_BLOCK:
        return True
    if name != NIXIE or getattr(ctx.activeSource, "ID", None) != NIXIE:
        return False
    entity = ctx.sourceEntity()
    if _overridden(ctx, entity) is not None:
        return True
    comp = entity.getComponent(NIXIE_COMPONENT) if entity is not None else None
    if comp is None:
        return False
    return Semaphores.isStateName(fullText(comp.hasCustomText, comp.customText, comp.redstoneStrength))


def _liveState(ctx, pos):
    entity = ctx.world.getEntityByPos(pos, ctx.dimensionId)
    comp = entity.getComponent(SIGNAL_COMPONENT) if entity is not None and entity.blockName == Semaphores.SIGNAL_BLOCK \
        else None
    return Semaphores.stateOf(comp.state) if comp is not None else Semaphores.INVALID


def signalOf(text, ctx):
    if ctx.sourceBlockName() == Semaphores.SIGNAL_BLOCK:
        pos = tuple(int(v) for v in ctx.sourcePos())
        return _liveState(ctx, pos).lower(), Semaphores.OVERRIDE_TICKS_FROM_SIGNAL, pos
    return Semaphores.parseState(text).lower(), Semaphores.OVERRIDE_TICKS_OTHER, None


def overrideLine(state, ctx):
    text = Semaphores.sourceText(Semaphores.stateOf(state), isSignalTarget(ctx))
    return text.decode("utf-8") if isinstance(text, bytes) else text
