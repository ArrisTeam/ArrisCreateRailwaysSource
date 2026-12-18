# -*- coding: utf-8 -*-

from ..Shared import Handcars


def registerHandcarsClient(ctx):
    from ..CreateSDK.HandcarsClient import addStyleSounds

    addStyleSounds(Handcars.STYLE, wheel=Handcars.COGS_SOUND, seated=Handcars.COGS_SOUND, steam=False)
