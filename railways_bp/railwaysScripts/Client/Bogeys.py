# -*- coding: utf-8 -*-

from ..Shared import Bogeys

COMPONENT = "BogeyComponent"


def registerBogeysClient(ctx):
    from ..CreateSDK.HandcarsClient import addStyleParticles, addStyleSounds

    for style in Bogeys.INVISIBLE_STYLES:
        addStyleSounds(Bogeys.styleOf(style), wheel=None, seated=None, steam=False)
        if addStyleParticles:
            addStyleParticles(Bogeys.styleOf(style), contact=None)
    if ctx.hasCapability("goggle_info_providers"):
        for block in Bogeys.GOGGLE_BLOCKS:
            ctx.ext.goggles.registerProvider(Bogeys.blockOf(block), _goggles)


def _goggles(ctx):
    entity = ctx["entity"]
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    if not ctx["wearingGoggles"] or comp is None:
        return None
    title = Bogeys.styleTitle(comp.style, ctx["blockName"])
    return {"rows": [{"label": "", "value": title, "color": "gold"}]} if title else None
