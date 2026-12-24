# -*- coding: utf-8 -*-

from ..Shared import Handcars


def registerHandcarsClient(ctx):
    from ..CreateSDK.HandcarsClient import addStyleSounds, loopVolumeOf

    extra = {"volume": 1.0} if loopVolumeOf else {}
    addStyleSounds(Handcars.STYLE, wheel=Handcars.COGS_SOUND, seated=Handcars.COGS_SOUND, steam=False, **extra)
