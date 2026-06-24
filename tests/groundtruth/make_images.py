"""Generate 32x32 ground-truth PNGs to load in MasterCTRL 'Image' mode while capturing USB.
Each crafted frame makes specific bytes appear on the wire so we can decode the protocol.
"""
import os, json
from PIL import Image

OUT = os.path.dirname(os.path.abspath(__file__))
W = H = 32

def save(name, px):
    im = Image.new("RGB", (W, H))
    im.putdata(px)
    im.save(os.path.join(OUT, name))
    print("wrote", name)

# --- solids: reveal channel order (RGB vs BGR vs GRB) and any per-frame header bytes ---
save("01_black.png",  [(0, 0, 0)] * (W*H))
save("02_white.png",  [(255, 255, 255)] * (W*H))
save("03_red.png",    [(255, 0, 0)] * (W*H))
save("04_green.png",  [(0, 255, 0)] * (W*H))
save("05_blue.png",   [(0, 0, 255)] * (W*H))
save("06_r64.png",    [(64, 0, 0)] * (W*H))   # mid value -> distinguishes brightness scaling

# --- XY-encoded: the single most informative frame. ---
# R encodes column, G encodes row, B constant. The order of (R,G,B) triples in the
# captured stream reveals the exact traversal (row-major full-grid? serpentine? LED-index order?).
px = []
for y in range(H):
    for x in range(W):
        px.append((x * 8, y * 8, 128))   # x,y in 0..31 -> 0..248
save("30_xy_encoded.png", px)

# --- column ramp (red) and row ramp (green): simpler cross-checks ---
save("31_colramp.png", [((x*8), 0, 0) for y in range(H) for x in range(W)])
save("32_rowramp.png", [(0, (y*8), 0) for y in range(H) for x in range(W)])

# --- single-pixel probes at known LED grid cells (from lamp-layout) ---
# topmost LED is grid (row=2,col=14)=index1; place lone white pixels to find origin/order.
def single(name, cells):
    px = [(0, 0, 0)] * (W*H)
    for (x, y, c) in cells:
        px[y*W + x] = c
    save(name, px)

single("40_probe_origin.png", [(0, 0, (255,255,255))])          # grid origin (NOT an LED -> sanity)
single("41_probe_topLED.png", [(14, 2, (255,255,255))])         # index 1
single("42_probe_corners.png", [
    (14, 2, (255,0,0)),    # top (idx 1)
    (3, 9, (0,255,0)),     # left-ish edge
    (28, 9, (0,0,255)),    # right-ish edge
    (15, 29, (255,255,0)), # bottom
])
print("done")
