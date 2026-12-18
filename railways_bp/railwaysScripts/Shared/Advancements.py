# -*- coding: utf-8 -*-

NAMESPACE = "railways"
ROOT = NAMESPACE + ":root"
STRANGE_TEA = NAMESPACE + ":strange_tea"
API_MODULE = "dolorAdvancementsScripts.Api.Server"
READY_EVENT = ("dolorAdvancements", "ExtensionApi", "ServerApiReady")
BACKGROUND = "textures/railways/gui/advancements"

NODES = (
    {"id": ROOT, "title": "欢迎来到汽鸣铁道", "description": "这里是火车的盛宴", "frame": "task",
     "icon": {"item": "railways:handcar", "aux": 0}, "background": BACKGROUND, "show_toast": False, "announce": False},
    {"id": STRANGE_TEA, "parent": ROOT, "title": "那不是红茶", "description": "喝下沙质涂料罐 §7(隐藏成就)", "frame": "goal",
     "icon": {"item": "create:builders_tea", "aux": 0}, "hidden": True},
)


def nodes():
    return [dict(node) for node in NODES]
