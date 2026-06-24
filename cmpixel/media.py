"""Image / GIF loading and the frame playback loop."""
import time

import numpy as np

from .canvas import Canvas, MASK


def _to_array(frame):
    """Accept a Canvas or an ndarray, return (32,32,3) uint8."""
    if isinstance(frame, Canvas):
        return frame.buf
    return np.asarray(frame, dtype=np.uint8)


def load_image(path, fit="cover"):
    from PIL import Image
    return Canvas.from_image(Image.open(path), fit=fit)


def iter_gif(path, fit="cover"):
    """Yield (32,32,3) frames of a GIF forever, honoring per-frame timing.
    Yields (array, duration_seconds)."""
    from PIL import Image, ImageSequence
    im = Image.open(path)
    frames = []
    for fr in ImageSequence.Iterator(im):
        dur = fr.info.get("duration", 100) / 1000.0
        frames.append((Canvas.from_image(fr.convert("RGB"), fit=fit).buf.copy(), max(0.02, dur)))
    while True:
        for f in frames:
            yield f


def play(device, frames, fps=None, duration=None, mask=False, clear_on_exit=True):
    """Drive the device from an iterable of frames (Canvas or ndarray).

    frames may yield either `arr` or `(arr, frame_duration)` tuples (GIF).
    fps overrides per-frame timing. duration = seconds to run (None = forever).
    """
    period = (1.0 / fps) if fps else None
    t_end = (time.monotonic() + duration) if duration else None
    try:
        for fr in frames:
            if isinstance(fr, tuple):
                arr, dur = fr
            else:
                arr, dur = fr, period or 0.066
            arr = _to_array(arr)
            if mask:
                arr = arr.copy()
                arr[~MASK] = 0
            device.send_array(arr)
            time.sleep(period if period is not None else dur)
            if t_end and time.monotonic() >= t_end:
                break
    except KeyboardInterrupt:
        pass
    finally:
        if clear_on_exit:
            device.fill((0, 0, 0))
