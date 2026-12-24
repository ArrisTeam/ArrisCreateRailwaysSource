# -*- coding: utf-8 -*-

from ..CreateSDK.ClientInteractions import registerBlockUseInterceptor, registerItemUseOnInterceptor
from ..CreateSDK.Ecs import System, registerSystem
from ..CreateSDK.ItemUseOverrides import addItemUseOverrideBlocks
from ..CreateSDK.TrackTargets import TARGETING_ITEMS
from ..QuModLibs.Client import clientApi
from ..Shared import Switches
from ..Shared.SwitchEcs import COMPONENT, poseMountedTile, registerBlocks
from .TrackOverlays import TARGET_COMPONENT, TrackOverlaySystem

SYSTEM_PRIORITY = 546
OVERLAY_PRIORITY = 547
CHECK_FRAMES = 10
WRENCH = "create:wrench"


def registerSwitchesClient(ctx):
    registerBlocks(ctx.ext)
    poseMountedTile(ctx)
    for block in Switches.BLOCKS:
        TARGETING_ITEMS[block] = Switches.POINT_TYPE
    registerSystem("ClientWorld", priority=SYSTEM_PRIORITY)(RailwaysSwitchVisualSystem)
    registerSystem("ClientWorld", priority=OVERLAY_PRIORITY)(RailwaysSwitchOverlaySystem)
    registerBlockUseInterceptor(_claims)
    registerItemUseOnInterceptor(_claims)
    if ctx.hasCapability("item_use_override_blocks"):
        addItemUseOverrideBlocks(sorted(Switches.BLOCKS))
    registerAutoBox(ctx.ext)
    if ctx.hasCapability("goggle_info_providers"):
        for block in Switches.BLOCKS:
            ctx.ext.goggles.registerProvider(block, _goggles)
    if ctx.hasCapability("clipboard_settings"):
        ctx.ext.clipboard.registerSettings(Switches.BRASS_SWITCH, (Switches.CLIPBOARD_KEY,))


def _claims(args):
    if args.get("blockName") not in Switches.BLOCKS:
        return False
    held = clientApi.GetEngineCompFactory().CreateItem(clientApi.GetLocalPlayerId()).GetCarriedItem() or {}
    return held.get("newItemName") != WRENCH


def _goggles(ctx):
    entity = ctx["entity"]
    comp = entity.getComponent(COMPONENT) if entity is not None else None
    if not ctx["wearingGoggles"] or comp is None:
        return None
    return {"rows": Switches.goggleRows(str(comp.state))}


def registerAutoBox(ext):
    if not all(ext.hasCapability(name) for name in ("value_box_registration", "value_box_icons", "value_box_rotate")):
        return False
    boxes = ext.valueBoxes
    for icon, texture in sorted(Switches.AUTO_ICON_TEXTURES.items()):
        boxes.registerIcon(icon, texture)
    box = boxes.box(Switches.AUTO_BOX_KEY, boxes.OPTION, offset=autoBoxOffset, rotate=autoBoxRotation, icon=autoBoxIcon,
                    needsWrench=True, tip=autoBoxTip)
    return bool(boxes.register([Switches.BRASS_SWITCH], [box]).get("ok"))


def _facing(view):
    return str(view.value(COMPONENT, "facing", "south"))


def _mode(view):
    mode = str(view.value(COMPONENT, "autoMode", Switches.MANUAL))
    return mode if mode in Switches.AUTO_ICONS else Switches.MANUAL


def autoBoxOffset(view, side):
    return Switches.autoBoxOffset(_facing(view))


def autoBoxRotation(view, side):
    return Switches.autoBoxRotation(_facing(view))


def autoBoxIcon(view):
    return Switches.AUTO_ICONS[_mode(view)]


def autoBoxTip(view, side):
    return [Switches.AUTO_MODE_TITLE, Switches.AUTO_MODE_TEXTS[_mode(view)]]


def wanted(comp, automatic):
    return (
        ("variable.sw_target", Switches.flagTarget(automatic, str(comp.state), int(comp.exits or 0))),
        ("variable.facing_ry", Switches.facingBoneYaw(str(comp.facing))),
        ("variable.set", 1.0),
    )


def push(info, pos, values, previous):
    current = info.GetBlockEntityMolangValue(pos, "variable.set")
    if current is None:
        return False
    if float(current) != 1.0:
        previous = None
    for index, (name, value) in enumerate(values):
        if previous is None or previous[index][1] != value:
            info.SetBlockEntityMolangValue(pos, name, value)
    return True


class RailwaysSwitchOverlaySystem(TrackOverlaySystem):
    requiredComponents = [COMPONENT, TARGET_COMPONENT]
    ENTITY = Switches.OVERLAY_ENTITY
    POINT_TYPE = Switches.POINT_TYPE
    ITEMS = tuple(Switches.BLOCKS)
    PREVIEW_INDEX = Switches.OVERLAYS.index("right_turn")

    def indexOf(self, entity):
        if not entity.getComponent(TARGET_COMPONENT).pointId:
            return None
        comp = entity.getComponent(COMPONENT)
        return Switches.overlayIndex(str(comp.state), int(comp.exits or 0))


class RailwaysSwitchVisualSystem(System):
    requiredComponents = [COMPONENT]

    def __init__(self, world):
        super(RailwaysSwitchVisualSystem, self).__init__(world)
        self._written = {}
        self._frame = 0

    def onEntityRemoved(self, entity):
        self._written.pop(entity.id, None)
        super(RailwaysSwitchVisualSystem, self).onEntityRemoved(entity)

    def onEntitySilentRemoved(self, entity):
        self._written.pop(entity.id, None)
        super(RailwaysSwitchVisualSystem, self).onEntitySilentRemoved(entity)

    def onDimensionChanged(self, toDimensionId):
        self._written = {}

    def update(self, dt=0):
        self._frame += 1
        check = self._frame % CHECK_FRAMES == 0
        info = None
        for entity in list(self._matchedEntities):
            comp = entity.getComponent(COMPONENT)
            if comp is None or not entity.active or entity.blockPos is None:
                continue
            values = wanted(comp, Switches.BLOCKS.get(entity.blockName, False))
            previous = self._written.get(entity.id)
            if previous == values and not check:
                continue
            if info is None:
                info = clientApi.GetEngineCompFactory().CreateBlockInfo(clientApi.GetLevelId())
            if push(info, tuple(int(v) for v in entity.blockPos), values, previous):
                self._written[entity.id] = values
