# -*- coding: utf-8 -*-

from ..Shared import ClientSettings

_settings = [None]


def registerSettings(ctx):
    settings = ctx.ext.settings
    settings.addSection(ClientSettings.SECTION, ClientSettings.SECTION_TITLE)
    for key, title, kind, default, options in ClientSettings.ROWS:
        if kind == ClientSettings.CHOICE:
            settings.addChoice(key, title, options, default=default, section=ClientSettings.SECTION)
        else:
            settings.addToggle(key, title, kind=kind, default=default, section=ClientSettings.SECTION)
    _settings[0] = settings


def get(key):
    settings = _settings[0]
    return ClientSettings.normalized(key, settings.get(key) if settings is not None else None)


def isEnabled(key):
    settings = _settings[0]
    if settings is None:
        return bool(ClientSettings.default(key))
    return bool(settings.isEnabled(key))


def inRange(pos, dimensionId=None):
    settings = _settings[0]
    return True if settings is None else bool(settings.inRange(pos, dimensionId))
