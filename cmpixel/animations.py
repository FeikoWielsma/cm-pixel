"""Procedural animations. Each is a generator yielding (32,32,3) uint8 frames.

All take a `speed` multiplier; most accept extra knobs. They run forever.
Frames are full-grid; the hexagon mask is applied by the player/device anyway.
"""
import numpy as np

from .canvas import GRID_W, GRID_H, MASK

_Y, _X = np.mgrid[0:GRID_H, 0:GRID_W].astype(np.float32)
_CX, _CY = (GRID_W - 1) / 2.0, (GRID_H - 1) / 2.0
_DX, _DY = _X - _CX, _Y - _CY
_R = np.sqrt(_DX**2 + _DY**2)
_ANG = np.arctan2(_DY, _DX)


def hsv_to_rgb(h, s, v):
    """h,s,v in [0,1] arrays -> (H,W,3) uint8."""
    h = (h % 1.0) * 6.0
    i = np.floor(h).astype(int)
    f = h - i
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    i = i % 6
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return (np.stack([r, g, b], axis=-1).clip(0, 1) * 255).astype(np.uint8)


def plasma(speed=1.0):
    t = 0.0
    while True:
        v = (np.sin(_X / 4.0 + t)
             + np.sin(_Y / 3.0 - t)
             + np.sin((_X + _Y) / 4.0 + t)
             + np.sin(_R / 3.0 - t))
        h = (v + 4) / 8.0
        yield hsv_to_rgb(h, np.ones_like(h), np.ones_like(h))
        t += 0.15 * speed


def rainbow(speed=1.0, vertical=False):
    t = 0.0
    base = _Y if vertical else _X
    while True:
        h = base / GRID_W + t
        yield hsv_to_rgb(h, np.ones_like(h), np.ones_like(h))
        t += 0.02 * speed


def swirl(speed=1.0):
    t = 0.0
    while True:
        h = (_ANG / (2 * np.pi)) + _R / 16.0 + t
        yield hsv_to_rgb(h, np.ones_like(h), np.ones_like(h))
        t += 0.05 * speed


def ripple(speed=1.0, color=None):
    t = 0.0
    while True:
        wave = (np.sin(_R - t) + 1) / 2.0
        if color is None:
            out = hsv_to_rgb((_R / 16.0 - t / 6.0), np.ones_like(wave), wave)
        else:
            out = (np.array(color, np.float32) * wave[..., None]).astype(np.uint8)
        yield out
        t += 0.3 * speed


def breathe(color=(0, 120, 255), speed=1.0):
    t = 0.0
    col = np.array(color, np.float32)
    while True:
        v = (np.sin(t) + 1) / 2.0
        frame = np.empty((GRID_H, GRID_W, 3), np.uint8)
        frame[:] = (col * v).astype(np.uint8)
        yield frame
        t += 0.08 * speed


def sparkle(color=(255, 255, 255), speed=1.0, fade=0.85, rate=6):
    buf = np.zeros((GRID_H, GRID_W, 3), np.float32)
    leds = np.argwhere(MASK)
    while True:
        buf *= fade
        for _ in range(int(rate * speed)):
            y, x = leds[np.random.randint(len(leds))]
            buf[y, x] = color
        yield buf.clip(0, 255).astype(np.uint8)


def fire(speed=1.0):
    heat = np.zeros((GRID_H + 2, GRID_W), np.float32)
    # fire palette: black -> red -> orange -> yellow -> white
    stops = np.array([[0, 0, 0], [80, 0, 0], [220, 50, 0],
                      [255, 160, 0], [255, 255, 120]], np.float32)
    xp = np.linspace(0, 1, len(stops))
    grad = np.stack([np.interp(np.linspace(0, 1, 256), xp, stops[:, c]) for c in range(3)], axis=-1)
    while True:
        heat[-1] = np.random.rand(GRID_W) * 255  # spark row at bottom
        # cool + rise
        nh = (heat[1:] * 0.5 + heat[:-1] * 0.0)
        rolled = (np.roll(heat, -1, axis=0) * 0.42 + heat * 0.30
                  + np.roll(heat, (-1, 1), (0, 1)) * 0.14
                  + np.roll(heat, (-1, -1), (0, 1)) * 0.14)
        heat[:] = rolled.clip(0, 255)
        idx = heat[:GRID_H].astype(int).clip(0, 255)
        yield grad[idx].astype(np.uint8)
        if speed != 1.0:
            pass


def starfield(speed=1.0, density=0.04):
    stars = []  # (x, y, z)
    while True:
        if np.random.rand() < density * 8:
            stars.append([np.random.uniform(-_CX, _CX), np.random.uniform(-_CY, _CY), 16.0])
        frame = np.zeros((GRID_H, GRID_W, 3), np.uint8)
        alive = []
        for s in stars:
            s[2] -= 0.4 * speed
            if s[2] <= 1:
                continue
            px = int(_CX + s[0] * 8 / s[2])
            py = int(_CY + s[1] * 8 / s[2])
            if 0 <= px < GRID_W and 0 <= py < GRID_H:
                b = int(255 * (1 - s[2] / 16))
                frame[py, px] = (b, b, b)
                alive.append(s)
        stars[:] = alive[-200:]
        yield frame


ANIMATIONS = {
    "plasma": plasma,
    "rainbow": rainbow,
    "swirl": swirl,
    "ripple": ripple,
    "breathe": breathe,
    "sparkle": sparkle,
    "fire": fire,
    "starfield": starfield,
}
