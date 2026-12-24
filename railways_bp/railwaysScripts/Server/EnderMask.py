# -*- coding: utf-8 -*-

import json

from ..QuModLibs.Server import serverApi
from ..Shared import Conductors
from .EventListen import listenServerEvent

compFactory = serverApi.GetEngineCompFactory()
ENDERMAN = "minecraft:enderman"
COMPONENT = "minecraft:looked_at"


def lookedAt():
    masks = ("carved_pumpkin",) + Conductors.CAPS
    return {
        "search_radius": 64.0, "set_target": "once_and_stop_scanning", "find_players_only": True,
        "min_looked_at_duration": 0.25,
        "filters": {"all_of": [{"test": "has_equipment", "domain": "head", "subject": "other", "operator": "not", "value": mask}
                               for mask in masks]},
    }


_payload = str(json.dumps(lookedAt(), sort_keys=True))


def registerEnderMask(ctx):
    listenServerEvent("AddEntityServerEvent", _onAdded)
    for entityId, info in (serverApi.GetEngineActor() or {}).items():
        if (info or {}).get("identifier") == ENDERMAN:
            _mask(entityId)


def _onAdded(args):
    if args.get("engineTypeStr") == ENDERMAN and args.get("id"):
        _mask(args["id"])


def _mask(entityId):
    compFactory.CreateEntityEvent(entityId).AddActorComponent(COMPONENT, _payload)
