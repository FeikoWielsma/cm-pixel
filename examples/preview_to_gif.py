"""Render animations/text to a GIF preview WITHOUT the hardware.

  python examples/preview_to_gif.py plasma out.gif
  python examples/preview_to_gif.py scroll:"HELLO" out.gif
Useful for developing effects on any machine.
"""
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, ".")
from cmpixel.canvas import MASK, GRID_W, GRID_H
from cmpixel.animations import ANIMATIONS
from cmpixel.font import scroll_text


def frames_for(spec, n=80):
    if spec.startswith("scroll:"):
        gen = scroll_text(spec.split(":", 1)[1])
        for _ in range(n):
            yield next(gen).buf
    elif spec in ANIMATIONS:
        gen = ANIMATIONS[spec]()
        for _ in range(n):
            yield next(gen)
    else:
        raise SystemExit(f"unknown spec: {spec} (try: {', '.join(ANIMATIONS)} or scroll:TEXT)")


def main():
    spec = sys.argv[1] if len(sys.argv) > 1 else "plasma"
    out = sys.argv[2] if len(sys.argv) > 2 else "preview.gif"
    imgs = []
    for arr in frames_for(spec):
        a = np.array(arr, dtype=np.uint8).copy()
        a[~MASK] = 20  # show hexagon outline area dim grey
        im = Image.fromarray(a, "RGB").resize((GRID_W * 10, GRID_H * 10), Image.NEAREST)
        imgs.append(im)
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=40, loop=0)
    print(f"wrote {out} ({len(imgs)} frames)")


if __name__ == "__main__":
    main()
