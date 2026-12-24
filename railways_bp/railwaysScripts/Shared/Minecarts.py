# -*- coding: utf-8 -*-

BENCHCART = "railways:benchcart"
WORKBENCH = "minecraft:crafting_table"
REACH_SQ = 32.0
SEARCH_REACH = 6


def withinReach(foot, cart):
    return bool(foot) and bool(cart) and sum((float(foot[i]) - float(cart[i])) ** 2 for i in range(3)) < REACH_SQ
