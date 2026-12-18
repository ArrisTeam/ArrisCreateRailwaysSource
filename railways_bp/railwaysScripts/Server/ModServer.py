# -*- coding: utf-8 -*-
from ..QuModLibs.Systems.Loader.Server import LoaderSystem

from ..CreateSDK import Presence
from .Registrations import STEPS

Presence.attach(LoaderSystem.getSystem(), "server", STEPS)
