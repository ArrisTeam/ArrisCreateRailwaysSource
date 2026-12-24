# -*- coding: utf-8 -*-

from .PickBoxTable import TABLE


def registerServer(ctx):
    _register("server")


def registerClient(ctx):
    _register("client")


def _register(side):
    from ..CreateSDK import PickBoxes

    registry = getattr(PickBoxes, side)
    for names, keys, rows in TABLE:
        fresh = [name for name in names if not registry.has(name)]
        if fresh:
            registry.register(fresh, PickBoxes.byStates(keys, rows))
