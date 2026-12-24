# -*- coding: utf-8 -*-

FACES = ("down", "up", "north", "south", "west", "east")
CLICK = 0.5
_FACING = {"north": "south", "south": "north", "west": "east", "east": "west"}


def facingOf(face):
    return _FACING.get(FACES[face] if 0 <= face < len(FACES) else "", "east")
