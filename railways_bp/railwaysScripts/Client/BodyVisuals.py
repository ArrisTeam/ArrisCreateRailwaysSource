# -*- coding: utf-8 -*-

from ..QuModLibs.Client import clientApi, levelId
from ..Shared import BodyVisuals
from .EventListen import listenClientEvent


def registerBodyVisuals(_ctx):
    listenClientEvent("OnLocalPlayerStopLoading", _onEntered)


def _onEntered(_args=None):
    if clientApi.GetSystem("ValkyrienBE", "ValkyrienBEClientSystem") is None:
        return
    render = clientApi.GetEngineCompFactory().CreateActorRender(levelId)
    for identifier, slots in sorted(BodyVisuals.GEOMETRY.items()):
        for slot, geometry in sorted(slots.items()):
            render.AddActorGeometry(identifier, slot, geometry)
        render.RebuildActorRender(identifier)
