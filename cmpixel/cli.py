"""Command-line interface:  cm-pixel <command> ...

Examples:
  cm-pixel color 255 0 0
  cm-pixel image photo.png
  cm-pixel gif spinner.gif
  cm-pixel text "HI" --color 0 255 0
  cm-pixel scroll "HELLO WORLD"
  cm-pixel anim plasma
  cm-pixel list
"""
import argparse
import itertools
import sys

from . import PixelDisplay
from .canvas import Canvas
from .animations import ANIMATIONS
from .font import draw_text, scroll_text
from . import media


def _common(p):
    p.add_argument("--fps", type=float, default=None, help="frames per second")
    p.add_argument("--duration", type=float, default=None, help="seconds to run, then stop")
    p.add_argument("--mask", action="store_true", help="zero pixels outside the hexagon")
    p.add_argument("--keep", action="store_true", help="don't clear the screen on exit")
    p.add_argument("--brightness", type=int, default=100, help="0-100 (host-side scale)")
    p.add_argument("--rotate", type=int, choices=[0, 90, 180, 270], default=0, help="rotate degrees")


def build_parser():
    ap = argparse.ArgumentParser(prog="cm-pixel", description="Drive the Atmos V2 Pixel screen.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("list", help="list available animations")

    sp = sub.add_parser("color", help="fill a solid color")
    sp.add_argument("r", type=int); sp.add_argument("g", type=int); sp.add_argument("b", type=int)
    _common(sp)

    sp = sub.add_parser("image", help="show an image file")
    sp.add_argument("path"); sp.add_argument("--fit", choices=["cover", "stretch"], default="cover")
    _common(sp)

    sp = sub.add_parser("gif", help="play a GIF")
    sp.add_argument("path"); sp.add_argument("--fit", choices=["cover", "stretch"], default="cover")
    _common(sp)

    sp = sub.add_parser("text", help="show static text (centered)")
    sp.add_argument("message"); sp.add_argument("--color", nargs=3, type=int, default=[255, 255, 255])
    _common(sp)

    sp = sub.add_parser("scroll", help="scroll text right-to-left")
    sp.add_argument("message"); sp.add_argument("--color", nargs=3, type=int, default=[255, 255, 255])
    _common(sp)

    sp = sub.add_parser("anim", help="run a procedural animation")
    sp.add_argument("name", choices=list(ANIMATIONS))
    sp.add_argument("--speed", type=float, default=1.0)
    _common(sp)

    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.cmd == "list":
        print("animations:", ", ".join(ANIMATIONS))
        return 0

    with PixelDisplay(brightness=getattr(args, "brightness", 100),
                      rotation=getattr(args, "rotate", 0)) as d:
        clear = not getattr(args, "keep", False)
        mask = getattr(args, "mask", False)
        dur = getattr(args, "duration", None)

        if args.cmd == "color":
            c = Canvas().fill((args.r, args.g, args.b))
            media.play(d, itertools.repeat(c), fps=args.fps or 5, duration=dur, mask=mask, clear_on_exit=clear)

        elif args.cmd == "image":
            c = media.load_image(args.path, fit=args.fit)
            media.play(d, itertools.repeat(c), fps=args.fps or 5, duration=dur, mask=mask, clear_on_exit=clear)

        elif args.cmd == "gif":
            media.play(d, media.iter_gif(args.path, fit=args.fit), fps=args.fps, duration=dur, mask=mask, clear_on_exit=clear)

        elif args.cmd == "text":
            c = draw_text(Canvas(), args.message, color=tuple(args.color))
            media.play(d, itertools.repeat(c), fps=args.fps or 5, duration=dur, mask=mask, clear_on_exit=clear)

        elif args.cmd == "scroll":
            gen = scroll_text(args.message, color=tuple(args.color))
            media.play(d, gen, fps=args.fps or 15, duration=dur, mask=mask, clear_on_exit=clear)

        elif args.cmd == "anim":
            gen = ANIMATIONS[args.name](speed=args.speed)
            media.play(d, gen, fps=args.fps or 30, duration=dur, mask=mask, clear_on_exit=clear)

    return 0


if __name__ == "__main__":
    sys.exit(main())
