"""Hardware-free smoke tests (run via: uv run --with pytest pytest)."""
import types

import numpy as np

from cmpixel import PixelDisplay, Canvas, NLED
from cmpixel.animations import ANIMATIONS
from cmpixel.font import render_text, draw_text, scroll_text


def test_all_animations_yield_valid_frames():
    for name, fn in ANIMATIONS.items():
        g = fn()
        fr = None
        for _ in range(15):
            fr = next(g)
        assert fr.shape == (32, 32, 3), name
        assert fr.dtype == np.uint8, name


def test_encoder_report_structure():
    sent = []
    d = PixelDisplay()
    d.dev = types.SimpleNamespace(write=lambda b: sent.append(bytes(b)))
    d.send_array(np.zeros((32, 32, 3), np.uint8))
    assert len(sent) == 28
    assert all(len(r) == 65 for r in sent)
    assert all(r[0] == 0x00 and r[1] == 0x80 and r[2] == 0xDD for r in sent)
    assert [(r[3] << 8) | r[4] for r in sent] == list(range(28))


def test_brightness_scales_linearly():
    sent = []
    d = PixelDisplay(brightness=50)
    d.dev = types.SimpleNamespace(write=lambda b: sent.append(bytes(b)))
    img = np.zeros((32, 32, 3), np.uint8)
    img[2, 14] = (200, 100, 50)         # the first LED (index 1)
    d.send_array(img)
    stream = b"".join(r[5:] for r in sent)[:NLED * 3]
    assert tuple(stream[:3]) == (100, 50, 25)


def test_text_and_canvas():
    assert render_text("HI 1").shape[0] == 5
    c = draw_text(Canvas(), "AB", color=(255, 0, 0))
    assert int(c.buf.any(-1).sum()) > 0
    assert next(scroll_text("HELLO")).buf.shape == (32, 32, 3)


def test_rubik_solver_returns_to_solved():
    from cmpixel.rubik import _Cube, _scramble

    def fp(cube):
        return {tuple(p): sorted((tuple(int(x) for x in n), tuple(c)) for n, c in s)
                for p, s in cube.cubies}

    c = _Cube()
    scr = _scramble(16)
    for a, l, dr in scr:
        c.turn(a, l, dr)
    for a, l, dr in [(a, l, -d) for (a, l, d) in reversed(scr)]:
        c.turn(a, l, dr)
    assert fp(c) == fp(_Cube())
