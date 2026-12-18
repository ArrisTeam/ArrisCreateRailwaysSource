# -*- coding: utf-8 -*-

from ..CreateSDK.RollerTrackReplaceClient import enableExtraMode, isTrackItem
from ..Shared import RollerTrackReplace


def registerRollerTrackReplaceClient(ctx):
    enableExtraMode(RollerTrackReplace.NAME, RollerTrackReplace.ICON, isTrackItem)
