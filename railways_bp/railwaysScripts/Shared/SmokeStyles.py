# -*- coding: utf-8 -*-

CARTOON, VANILLA, OLD = "cartoon", "vanilla", "old"
STYLES = (CARTOON, VANILLA, OLD)
QUALITIES = (("low", 16), ("medium", 32), ("high", 64), ("ultra", 256))
OLD_TEXTURE = "textures/railways/particle/old_smoke_%d"
VANILLA_TEXTURE = "textures/particle/campfire_smoke"
EXTRA_TEXTURE = "textures/particle/particles"

CARTOON_STILL = "railways:smoke_puff"
VANILLA_STILL, VANILLA_MOVING = "railways:smoke_vanilla", "railways:smoke_vanilla_moving"
EXTRA_STILL, EXTRA_MOVING = "railways:smoke_extra", "railways:smoke_extra_moving"

STILL_RATE = 5.5
TICKS = 20.0
OLD_STILL_LIFETIME = 400
OLD_STILL_ALPHA, OLD_MOVING_ALPHA = 0.25, 0.1
OLD_STILL_BRIGHTNESS, OLD_MOVING_BRIGHTNESS = 0.3, 0.1
OLD_FADE_TICKS, OLD_FADE_PER_TICK = 100, 0.015
DYE_RGB = (0xF9FFFE, 0xF9801D, 0xC74EBD, 0x3AB3DA, 0xFED83D, 0x80C71F, 0xF38BAA, 0x474F52, 0x9D9D97, 0x169C9C, 0x8932B8,
           0x3C44AA, 0x835432, 0x5E7C16, 0xB02E26, 0x1D1D21)


def oldEffect(size, moving):
    return "railways:smoke_old%s_%d" % ("_moving" if moving else "", size)


def qualitySize(quality):
    return dict(QUALITIES).get(quality, 64)


def oldLife(lifetimeTicks, alpha):
    fadeStart = max(0, lifetimeTicks - OLD_FADE_TICKS)
    life = min(float(lifetimeTicks), fadeStart + alpha / OLD_FADE_PER_TICK)
    return life / TICKS, fadeStart / TICKS


def tint(column, stationary):
    if 2 <= column < 2 + len(DYE_RGB):
        value = DYE_RGB[column - 2]
        return ((value >> 16) & 255) / 255.0, ((value >> 8) & 255) / 255.0, (value & 255) / 255.0
    brightness = OLD_STILL_BRIGHTNESS if stationary else OLD_MOVING_BRIGHTNESS
    return brightness, brightness, brightness


def _spread(spread):
    return {"variable.dx": spread[0], "variable.dy": spread[1], "variable.dz": spread[2]}


def _oldVariables(column, stationary, thick):
    r, g, b = tint(column, stationary)
    return {"variable.r": r, "variable.g": g, "variable.b": b, "variable.thick": 1.0 if thick else 0.0}


def stillEmitters(look, pos, column, spread):
    style, quality, thick = look
    x, y, z = pos
    if style == VANILLA:
        main = (VANILLA_STILL, (x, y - 0.5, z), _spread(spread))
    elif style == OLD:
        variables = _spread(spread)
        variables.update(_oldVariables(column, True, thick))
        main = (oldEffect(qualitySize(quality), False), (x, y, z), variables)
    else:
        return [(CARTOON_STILL, (x, y, z), dict(_spread(spread), **{"variable.color": column}))]
    return [main, (EXTRA_STILL, (x, y - 0.6, z), _spread(spread))]


def trailVelocity(style, speedMultiplier):
    main = 0.07 * speedMultiplier / 25.0 if style == VANILLA else 0.07 * speedMultiplier * 0.1
    return main * TICKS, 0.005 * speedMultiplier * TICKS


def trailEmitters(look, mouth, column, spread, speedMultiplier, count, lifetimeTicks):
    style, quality, thick = look
    x, y, z = mouth
    main, extra = trailVelocity(style, speedMultiplier)
    variables = _spread(spread)
    variables["variable.vy"] = main
    if style == VANILLA:
        first = (VANILLA_MOVING, (x, y, z), variables, count)
    else:
        variables.update(_oldVariables(column, False, thick))
        life, fade = oldLife(lifetimeTicks, OLD_MOVING_ALPHA)
        variables.update({"variable.life": life, "variable.fade": fade})
        first = (oldEffect(qualitySize(quality), True), (x, y + 0.5, z), variables, count * (3 if thick else 1))
    extraVariables = _spread(spread)
    extraVariables["variable.vy"] = extra
    return [first, (EXTRA_MOVING, (x, y - 0.1, z), extraVariables, count)]
