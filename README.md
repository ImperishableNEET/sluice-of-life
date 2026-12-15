# Sluice of Life

**IMPERISHABLE_NEET, 2026**

Sluice of Life is an experimental first-person NES raycaster demo inspired by Doom and Build Engine games. It runs on an NTSC NES with an MMC3 cartridge. The NES CPU renders an original room with an overlook, stairs, a sloped spillway, and a bridge you can cross or walk beneath. The floodgate rotates and changes collision and sightlines. The mirror reflects the view around a blind corner, and the lift exposes a firing slot on the way down.

**[Play in your browser](https://imperishableneet.github.io/sluice-of-life/)** · **[Download the NES ROM](release/sluice-of-life.nes)** · **[Watch the 28-second showcase](media/mirror-first.mp4)** · [Benchmark data](benchmarks/adaptive-final.json)

[![Sluice of Life NES title screen](media/controls.png)](https://imperishableneet.github.io/sluice-of-life/)

The two bridge views share the same position and heading at different elevations.

| Under the bridge | On the bridge |
| --- | --- |
| ![The lower spillway route underneath the bridge](media/under-bridge.png) | ![Looking down into the spillway from the deck](media/bridge-deck.png) |
| **Security mirror** | **Floodgate open** |
| ![The drone reflected in the security mirror](media/security-mirror.png) | ![The open floodgate and the passage beyond](media/floodgate-open.png) |

## Play

[Open the browser player](https://imperishableneet.github.io/sluice-of-life/) and choose **Play Sluice of Life**. Press **X** or tap **Fire** to start the hydraulic run. Press **Enter** or tap **Start** for checkpoint practice. Use the arrow keys to move and turn, **X** to fire, **Z** for the gate or shutter, and **Shift** for the lift. Press **N** to jump to the next checkpoint. On a phone, tap **Start**, then use the D-pad with **Fire**, **Gate / shutter**, or **Lift**. Tap **Next** to change checkpoints. Gamepads are also supported.

For local play, open the ROM in an NES emulator that supports MMC3. Press **A** for the hydraulic run or **Start** for checkpoint practice. The demo was tested in JSNES 3.1.0. Physical NES testing is pending.

| NES control | Action |
| --- | --- |
| Up / Down | Move forward / backward |
| Left / Right | Turn |
| A | Fire |
| B | Toggle the floodgate or shutter, depending on location |
| Select | Toggle the lift |
| Start | Reset the current checkpoint |
| Start + B | Cycle showcase checkpoints |

## Light all six lamps

In the hydraulic run, cross the open floodgate, climb onto the bridge deck, clear the mirror drone, close the shutter to power the lift, clear the lift drone, then descend the stairs and pass through the opening exit gate. The spillway drains after the gate crossing. Start restarts the run.

In practice, each checkpoint has one task. The orange lamp marks your current checkpoint. Cleared lamps stay lit through retries and checkpoint changes until you power off or reload the ROM.

1. Pass under the bridge, open the gate, and loop around to reach the deck.
2. Swing the floodgate open and walk through.
3. Find the drone in the mirror, round the corner and fire directly.
4. Ride the lift down and fire through the slot as it comes into view.
5. Close the window shutter.
6. Descend the stairs to the lower landing.

![All six lamps lit](media/all-done.png)

## Animated title

![Sluice of Life animated NES title screen](media/title.gif)

The waterline and glint use 120 frames of tile graphics. The MMC3 switches two 1 KiB graphics banks every other video frame, leaving the controls and credit in place. The cartridge uses 64 KiB PRG ROM and 256 KiB CHR ROM.

## Renderer

The engine ray-marches a BSP-classified room with fixed-point arithmetic. Height varies across the spillway plane, and the bridge clips an interval out of each affected view column so the renderer can show space on either side of it. The 45-degree mirror reflects a ray's position and direction and continues tracing into the same room.

The showcase switches between **32 and 48 rays** while holding the horizontal field of view at about **77 degrees**. It favors 32 rays throughout the bridge area and uses recent rendering time to adjust quality elsewhere. The APU supplies the lift motor and dock chime, floodgate ratchet and latch, and shutter pitch sweeps.

The colour pass averages **10.67 fresh views per second in Mesen 2.1.1 (NTSC)** across eight matched poses, down from **11.23** before the pass. JSNES measured **10.68**, down from **11.23**. Every pose slowed slightly with the added wall shading and palette selection. All eight still used the same ray widths and sample counts. Mesen recorded no late scroll writes.

The scene uses charcoal overhead, gray checker-patterned floors, directionally shaded concrete walls with a darker distance band, cyan water, amber bridge metal with a dark underside, and a red floodgate. The NES shares one three-colour palette plus black across each 16×16 background area. The amber bridge palette takes priority when it shares an area with water or the gate. Fine edges can pick up a neighbour's tint, so surface patterns and lightness carry detail inside each area. The game still uploads views over three vblanks.

## Build from source

Python 3.11 was used for the release build. From the repository root:

```sh
python -m pip install -r requirements.txt
python src/build_showcase_finish.py
```

The build writes `build/sluice-of-life.nes`. The shipped ROM and its SHA-256 checksum are in [release/](release/). The assembly files and Python ROM builders are in [src/](src/).

## Reproduce the capture and benchmark

Use Node.js 22 or later. Run these commands from the repository root:

```sh
npm ci
npm run capture
```

The JSNES script follows the showcase route, checks the room mechanics, and records the eight stationary benchmark poses. It writes raw RGB video, 48 kHz stereo PCM, frame markers, and measurements to `capture/`. Allow roughly 400 MB for the raw capture. Set `SLUICE_ROM` to an absolute path to benchmark a different local build.


For cycle-timed measurements, configure an NES controller on port 1 in Mesen 2.1.1 and run the headless Lua benchmark with the NTSC ROM.

```sh
Mesen --enableStdout --testRunner src/benchmark_mesen.lua release/sluice-of-life.nes
```

Both emulators measure completed viewport presentations per emulated second. The benchmark does not count repeated TV refreshes as new views.
