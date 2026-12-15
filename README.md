# Sluice of Life

**IMPERISHABLE_NEET, 2026**

Sluice of Life is an experimental first-person NES raycaster demo inspired by Doom and Build Engine games.

**[Play in your browser](https://imperishableneet.github.io/sluice-of-life/)** · **[Download the NES ROM](release/sluice-of-life.nes)** · **[Watch the 28-second showcase](media/mirror-first.mp4)** · [Benchmark data](benchmarks/adaptive-final.json)

Walk beneath a bridge, loop around and cross its deck, then use a working security mirror to spot a drone around a blind corner.

[![Sluice of Life NES title screen](media/controls.png)](https://imperishableneet.github.io/sluice-of-life/)

The two bridge views share the same position and heading at different elevations.

| Under the bridge | On the bridge |
| --- | --- |
| ![The lower spillway route underneath the bridge](media/under-bridge.png) | ![Looking down into the spillway from the deck](media/bridge-deck.png) |
| **Security mirror** | **Floodgate open** |
| ![A figure with a human face reflected in the security mirror](media/security-mirror.png) | ![The open floodgate and the passage beyond](media/floodgate-open.png) |

[Lift firing slot](media/lift-firing-slot.png)

## Play

Open the browser player or load the ROM in an NTSC NES emulator with MMC3 support. Tested in Mesen 2.1.1 and JSNES 3.1.0. Physical NES testing is pending.

| Action | Keyboard | Touch | NES pad |
| --- | --- | --- | --- |
| Start the game | Enter | Start | Start |
| Open Scene Select at the title screen | N | Scenes | Select |
| Move and turn | Arrow keys | D-pad | D-pad |
| Fire | X | Fire | B |
| Use nearby gate, shutter, or lift | Z | Use | A |
| Restart the game or retry a scene | Enter | Start | Start |
| Next scene in Scene Select | N | Scenes | Select |

The browser also supports gamepads.

## Light all six lamps

Explore the facility and get its machinery working. Light all six lamps to open the exit, then walk through to finish. The counter below the lamps shows how many are lit. Scene Select lets you revisit individual encounters. Cleared lamps stay lit as you retry or switch scenes.

## Animated title

![Sluice of Life animated NES title screen](media/title.gif)

The waterline and glint use 120 frames of tile graphics. The MMC3 switches two 1 KiB graphics banks every other video frame, leaving the controls and credit in place. The cartridge uses 64 KiB PRG ROM and 256 KiB CHR ROM.

## Renderer

The engine ray-marches a BSP-classified room with fixed-point arithmetic. Height varies across the spillway plane, and the bridge clips an interval out of each affected view column so the renderer can show space on either side of it. The 45-degree mirror reflects a ray's position and direction and continues tracing into the same room.

The showcase switches between **32 and 48 rays** while holding the horizontal field of view at about **77 degrees**. It favors 32 rays throughout the bridge area and uses recent rendering time to adjust quality elsewhere. The APU supplies the lift motor and dock chime, floodgate ratchet and latch, and shutter pitch sweeps.

The colour pass averages **10.67 fresh views per second in Mesen 2.1.1 (NTSC)** and **10.68 in JSNES 3.1.0**. Both are down about **5%** from 11.23 across the same eight poses, with matching ray widths and sample counts. Mesen recorded no late scroll writes. [Per-pose benchmark data](benchmarks/adaptive-final.json)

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
