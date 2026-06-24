# cm-pixel — reverse engineering notes

Goal: open-source library to drive the pixel screen on the **Cooler Master MasterLiquid
Atmos II Pixel LED** AIO. Screen only (no pump/fan — those are PWM, not USB).

## Device
- USB descriptor name: **"Atmos V2 - Pixel"**
- VID `0x2516` (Cooler Master; decimal **9494** — CM keys devices internally as `9494_<pid>`)
- PID `0x021C` (decimal 540)
- USB **composite device, 3 HID interfaces** (MI_00/01/02), standard `HidUsb` driver
  → no driver swap needed; talk via hidapi/`hid` from any language
- Panel geometry: 28 x 26 grid, hexagon-masked (≈ which cells are live LEDs = TBD)

## Software architecture (MasterCTRL, C:\Program Files\Cooler Master\MasterControl)
- `MasterControl\...\MasterCTRL.exe` — **Electron** UI. Logic bundled in
  `resources\app.asar` → extracted to `re/` (main.js, renderer.js, preload.js).
- The Electron app does **NOT** open USB directly. It loads a native addon
  `resources\build\Release\mcsdk-api.node` (+ `MCSDK.dll`) and communicates over
  **MQTT** (bundled mosquitto) with the background service…
- **`CMAgent.exe`** (43 MB native) = the actual USB talker. String scan confirms it
  links **hidapi + libusb** and calls `hid_open` / `hid_write`, with symbols like
  `SetImage`, `frame`, `pixel`, `9494`, `vid`. **This is where the wire protocol lives.**
- Pixel rendering is host-side: app rasterizes frames (Piskel-based editor in
  `renderer_pixelart`) → hands pixel/image data to agent → agent writes HID reports.

### Implication for RE
The raw HID report layout is in native code (CMAgent.exe), not the JS. So:
- **USB capture (USBPcap + Wireshark)** is the authoritative route to the wire bytes.
- JS gives high-level frame model + asset/font/gradient handling (useful context).
- CMAgent.exe strings (SetImage/frame/etc.) help label the captured packets.

## Useful asset locations
- `assets\PixelLed\` — char / lowercase / multibytechar / color / sysgradient (panel fonts)
- `MasterControl\resources\PixelImages` — built pixel images
- `assets\DeviceLogo\pixel_LogoPreview.gif` — default boot logo

## Protocol model (extracted from CMAgent.exe symbols + capabilities JSON)

CMAgent is built with full MSVC symbols (paths like `...\mc-agent\src\LEDPixelSubDevice.cpp`).
Each device type = a `*SubDevice` C++ class. **Our screen = `LEDPixelSubDevice`.**
(Other relevant: `DisplayCtrlSubDevice` = round LCDs, `ARGBCtrlSubDevice` = RGB headers.)

### Device capabilities JSON (verbatim source → `re/pixel_caps.json`)
- `ssr-vs`: **format `rgb888`, width 32, height 32, interface 1, maxFps 15, maxFrameCount 212, pixelStyle true**
- `displayMode2`: `off` | `ssr` | `flash`   (ssr = host-streamed frames; flash = stored on device)
- `ssrPlayerMode.mode`: stillImageFile | animatedGIF | systemInfo | digitalClockFace | marquee | carousel
- `brightness`: 0–100
- `rotation`: 0 / 90 / 180 / 270
- `color`: default white
- `lamp-layout`: **count 556**, 1024-element (32×32 row-major) array → `re/lamp_layout_32x32.json`

### Hexagon geometry — SOLVED (no sniffing needed)
- Addressing grid is **32×32 = 1024 cells**; **556 are real LEDs** in a hexagon.
- `lamp-layout[row*32 + col]` = 1-based LED index, or 0 = no LED.
- Ordering is **boustrophedon/serpentine** (rows alternate L→R / R→L), e.g. `1,2,3,4` then `10,9,8,7,6,5`.
- Reshaping the array to 32×32 reproduces the exact product-photo hexagon (verified).
- NOTE: user-quoted "28×26" is the visible content area; true addressing grid is 32×32.

### Known methods on LEDPixelSubDevice
RenderCallback (takes json incl. `std::vector<unsigned char>` = frame bytes), Introspect,
RealizeStates, FetchStates, SetSuspenMode(bool), SetPowerStates(bool), DeleteAllSuspend,
OnSystemTerminating. Config blobs: activeConfig, flashConfig, imagefileConfig,
textmarqueeConfig, carouselConfig, systemInfoConfig, clockConfig.
Transport primitives (shared protocol): SendSubCommand(int,int,uchar), SendKeepAlive,
WriteHardwareConfig, SendGenericDeviceSubCommand, ReadInterrupt* — all reportId-based HID.

### HID transport (read from descriptors via ctypes, no admin — `re/hid_caps2.py`)
Device 2516:021C exposes 3 HID collections:
- **iface 0** `UsagePage 0xffff Usage 0x0002`: Output=2, **Feature=49** → command/config channel
  (49 = 1 reportId + 48; matches SendSubCommand / brightness / rotation / displayMode).
- **iface 1** `UsagePage 0xff01 Usage 0x0001`: **Input=65, Output=65**, Feature=9 → **FRAME channel**
  (65 = reportId byte + 64-byte payload). Frame streamed as N×64B output reports.
  32×32×3 = 3072 B ÷ 64 = 48 data chunks (+ header). [Open Q: 3072 full-grid vs 556×3=1668 LEDs-only.]
- iface 2 `UsagePage 0x0001 Usage 0x0002`: dummy mouse collection, ignore.

hidapi cannot sniff the official app's writes (other-process), so we still need USBPcap to see
the exact bytes the app sends. Capture requires **admin** (agent shell is not elevated → user runs it).

### Ground-truth method (no live-draw needed)
App modes available to user: Image / Text Marquee / Carousel / System Info / Clock / GIF (Piskel).
**Image mode** = upload a still image file → app rasterizes to 32×32 and streams it = perfect ground
truth. Load crafted 32×32 PNGs (solid colors, gradients, single-pixel probes) while capturing.

### STILL UNKNOWN (→ needs USB capture)
- Exact HID **report id**, command/opcode header, and how a 32×32×3 = 3072-byte frame is
  **chunked** across HID output reports on interface 1.
- The `ssr` enter/keepalive handshake sequence and brightness/rotation set commands on the wire.

## Status
- [x] Identify device (VID/PID, HID transport)  → 2516:021C, HID, interface MI_01
- [x] Identify software stack + who owns USB     → CMAgent.exe (hidapi/libusb)
- [x] Frame format + geometry                    → 32×32 rgb888, 556-LED hexagon
- [x] Hexagon coordinate → LED-index mapping     → lamp_layout_32x32.json
- [ ] USB capture → decode report framing (ssr stream + brightness/rotation)
- [ ] Minimal Python push-one-frame PoC
- [ ] Library API + release
