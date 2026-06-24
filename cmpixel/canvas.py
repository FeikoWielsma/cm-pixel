"""32x32 RGB canvas with the hexagon LED mask baked in."""
import json
import os

import numpy as np

GRID_W = GRID_H = 32

_LAYOUT = json.load(open(os.path.join(os.path.dirname(__file__), "layout.json")))
# boolean mask: True where a real LED exists
MASK = np.array(_LAYOUT, dtype=bool).reshape(GRID_H, GRID_W)
# (y, x) coords of every lit LED, handy for procedural effects
LED_YX = np.argwhere(MASK)


class Canvas:
    """A (32, 32, 3) uint8 framebuffer. Pixels outside the hexagon are ignored
    by the device, but `apply_mask()` can zero them for clean previews."""

    def __init__(self, fill=(0, 0, 0)):
        self.buf = np.zeros((GRID_H, GRID_W, 3), dtype=np.uint8)
        if any(fill):
            self.buf[:] = fill

    # --- basics ---
    def clear(self):
        self.buf[:] = 0
        return self

    def fill(self, rgb):
        self.buf[:] = rgb
        return self

    def set_pixel(self, x, y, rgb):
        if 0 <= x < GRID_W and 0 <= y < GRID_H:
            self.buf[y, x] = rgb
        return self

    def get_pixel(self, x, y):
        return tuple(int(c) for c in self.buf[y, x])

    # --- bulk ---
    @classmethod
    def from_array(cls, arr):
        c = cls()
        a = np.asarray(arr, dtype=np.uint8)
        c.buf[:] = a[:GRID_H, :GRID_W, :3]
        return c

    @classmethod
    def from_image(cls, img, fit="cover"):
        """img: PIL.Image -> 32x32 Canvas. fit='cover' crops, 'stretch' distorts."""
        from PIL import Image
        img = img.convert("RGB")
        if fit == "cover":
            w, h = img.size
            s = max(GRID_W / w, GRID_H / h)
            img = img.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
            w, h = img.size
            left, top = (w - GRID_W) // 2, (h - GRID_H) // 2
            img = img.crop((left, top, left + GRID_W, top + GRID_H))
        else:
            img = img.resize((GRID_W, GRID_H), Image.LANCZOS)
        return cls.from_array(np.asarray(img))

    def paste(self, arr, x=0, y=0):
        """Blit a (h, w, 3) array at (x, y), clipped to the grid."""
        a = np.asarray(arr, dtype=np.uint8)
        h, w = a.shape[:2]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(GRID_W, x + w), min(GRID_H, y + h)
        if x1 <= x0 or y1 <= y0:
            return self
        self.buf[y0:y1, x0:x1] = a[y0 - y:y1 - y, x0 - x:x1 - x, :3]
        return self

    def apply_mask(self):
        self.buf[~MASK] = 0
        return self

    def to_image(self, scale=12):
        from PIL import Image
        im = Image.fromarray(self.buf, "RGB")
        if scale != 1:
            im = im.resize((GRID_W * scale, GRID_H * scale), Image.NEAREST)
        return im
