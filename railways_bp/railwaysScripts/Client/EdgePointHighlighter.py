# -*- coding: utf-8 -*-

from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.TrackMaterialFamily import isTrackBlock
from ..QuModLibs.Client import clientApi, levelId
from ..Shared import TrackBuffers

compFactory = clientApi.GetEngineCompFactory()
SYSTEM_PRIORITY = 548
WRENCH = "create:wrench"
COLOR = (0.0, 1.0, 0.498)
INFLATE = 1.0 / 32
TRACK_BOX_HEIGHT = 6.0 / 16
MAX_PAIRS = 8
_ext = [None]


def registerEdgePointHighlighter(ctx):
    _ext[0] = ctx.ext
    registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysEdgePointHighlighter)


def targetOf(blockPos, targetTrack):
    if not isinstance(targetTrack, (list, tuple)) or len(targetTrack) != 3:
        return None
    return tuple(int(blockPos[i]) + int(targetTrack[i]) for i in range(3))


def pairsAt(pos, targets, pointedIsTrack):
    pairs = []
    for blockPos, track in targets:
        if blockPos == pos or (pointedIsTrack and track == pos):
            pairs.append((blockPos, track))
    return pairs[:MAX_PAIRS]


def boxes(pair):
    (bx, by, bz), (tx, ty, tz) = pair
    block = ((bx - INFLATE, by - INFLATE, bz - INFLATE), (bx + 1 + INFLATE, by + 1 + INFLATE, bz + 1 + INFLATE))
    track = ((tx, ty, tz), (tx + 1, ty + TRACK_BOX_HEIGHT, tz + 1))
    return block, track


def _holdingWrench():
    itemComp = compFactory.CreateItem(clientApi.GetLocalPlayerId())
    carried = itemComp.GetCarriedItem() or {}
    if carried.get("newItemName") == WRENCH:
        return True
    offhand = itemComp.GetPlayerItem(clientApi.GetMinecraftEnum().ItemPosType.OFFHAND, 0) or {}
    return offhand.get("newItemName") == WRENCH


class RailwaysEdgePointHighlighter(System):
    requiredComponents = ["TrackTargetComponent"]

    def update(self, dt=0):
        if _ext[0] is None or not _holdingWrench():
            return
        pick = compFactory.CreateCamera(levelId).PickFacing() or {}
        if pick.get("type") != "Block":
            return
        pos = (int(pick["x"]), int(pick["y"]), int(pick["z"]))
        targets = []
        for entity in list(self._matchedEntities):
            comp = entity.getComponent("TrackTargetComponent")
            if comp is None or not entity.active or entity.blockPos is None or comp.pointType == TrackBuffers.POINT_TYPE:
                continue
            blockPos = tuple(int(v) for v in entity.blockPos)
            track = targetOf(blockPos, comp.targetTrack)
            if track is not None:
                targets.append((blockPos, track))
        block = compFactory.CreateBlockInfo(levelId).GetBlock(pos) or (None, 0)
        outline = _ext[0].outline
        for index, pair in enumerate(pairsAt(pos, targets, isTrackBlock(block[0]))):
            (blockLo, blockHi), (trackLo, trackHi) = boxes(pair)
            outline.showAabb("edge_block_%d" % index, blockLo, blockHi, COLOR)
            outline.showAabb("edge_track_%d" % index, trackLo, trackHi, COLOR)
