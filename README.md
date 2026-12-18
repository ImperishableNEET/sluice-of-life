# Sluice of Life

**IMPERISHABLE_NEET, 2026**

Sluice of Life is an experimental first-person NES raycaster demo inspired by Doom and Build Engine games.

**[Play MMC3](https://imperishableneet.github.io/sluice-of-life/)** Â· **[Play MMC5](https://imperishableneet.github.io/sluice-of-life/?edition=mmc5)** Â· **[Download the NES ROM](release/sluice-of-life.nes)** Â· **[Watch the 28-second showcase](media/mirror-first.mp4)** Â· [Benchmark data](benchmarks/adaptive-final.json)

Walk beneath a bridge, loop around and cross its deck, then use a working security mirror to spot a drone around a blind corner.

[![Sluice of Life NES title screen](media/controls.png)](https://imperishableneet.github.io/sluice-of-life/)

The two bridge views share the same position and heading at different elevations.

| Under the bridge | On the bridge |
| --- | --- |
| ![The lower spillway route underneath the bridge](media/under-bridge.png) | ![Looking down into the spillway from the deck](media/bridge-deck.png) |
| **Security mirror** | **Floodgate open** |
| ![A figure with a human face reflected in the security mirror](media/security-mirror.png) | ![The open floodgate and the passage beyond](media/floodgate-open.png) |

[Lift firing slot](media/lift-firing-slot.png)

## MMC5 edition

[Play the textured edition](https://imperishableneet.github.io/sluice-of-life/?edition=mmc5) Â· [Download the MMC5 ROM](release/sluice-of-life-mmc5.nes)

| Spillway | Bridge deck | Floodgate |
| --- | --- | --- |
| ![Cyan ripples](media/mmc5-spillway-head.png) | ![Riveted deck](media/mmc5-on-the-bridge.png) | ![Red steel panels](media/mmc5-floodgate-shut.png) |

The MMC5 cartridge gives each 8Ã—8 background tile its own palette and pattern bank. Water picks up ripples, metal gains seams and rivets, and less of the surrounding concrete takes on the bridge colour. The tile patterns repeat in screen space. Both editions use the same map, six objectives and 32/48-ray renderer.

The current builds averaged **10.64 fresh views/s on MMC3** and **9.88 on MMC5** in Mesen 2.1.1. The extra material work costs about 7% at the same ray counts. [Eight-pose results](benchmarks/mmc5.json)

[Watch side by side](media/mmc5-comparison.mp4) · [MMC5 gameplay](media/mmc5.mp4) · [Tile packer gameplay](media/packer-simulation.mp4)

Both JSNES captures start together and run at native speed. The comparison uses MMC5 audio and holds the simulation’s final frame after it finishes.

### Experimental cartridge hardware

[Try the tile packer simulation](https://imperishableneet.github.io/sluice-of-life/?edition=packer) · [Compare all eight poses](benchmarks/packer.json)

The NES still casts every ray. It sends the resulting vertical strips to a simulated cartridge circuit that combines adjacent samples into background tiles and selects their textures and palettes. The best place to feel the difference is a turn beside the bridge.

In JSNES 3.1.0 the textured edition averaged **9.88 fresh views/s** and the simulation averaged **11.21**. The CPU pays for each port write. The model assumes the circuit finishes between writes without slowing down the CPU. Physical hardware timing remains untested.

The experimental binary requires the [JSNES extension](web/packer.js). The browser download offers the standard MMC5 ROM. To reproduce the simulation after running `npm ci`, use a POSIX shell from the repository root.

```sh
python src/build_showcase_finish.py --packer
SLUICE_PACKER=1 SLUICE_ROM="$PWD/build/experimental-packer.bin" node src/record_showcase.cjs build/packer-test final
```

## Play

Open the browser player or load the ROM in an NTSC NES emulator with support for the selected mapper (MMC3 or MMC5). Tested in Mesen 2.1.1 and JSNES 3.1.0. Physical NES testing is pending.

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

The earlier MMC3 colour pass averaged **10.67 fresh views per second in Mesen 2.1.1 (NTSC)** and **10.68 in JSNES 3.1.0**. Both are down about **5%** from 11.23 across the same eight poses, with matching ray widths and sample counts. Mesen recorded no late scroll writes. [Per-pose benchmark data](benchmarks/adaptive-final.json)

The scene uses charcoal overhead, gray checker-patterned floors, directionally shaded concrete walls with a darker distance band, cyan water, amber bridge metal with a dark underside, and a red floodgate. The NES shares one three-colour palette plus black across each 16Ã—16 background area. The amber bridge palette takes priority when it shares an area with water or the gate. Fine edges can pick up a neighbour's tint, so surface patterns and lightness carry detail inside each area. The game still uploads views over three vblanks.

## Build from source

Python 3.11 was used for the release build. From the repository root:

```sh
python -m pip install -r requirements.txt
python src/build_showcase_finish.py
python src/build_showcase_finish.py --mmc5
```

The builds write `build/sluice-of-life.nes` and `build/sluice-of-life-mmc5.nes`. Both shipped ROMs and their SHA-256 checksums are in [release/](release/). The assembly files and Python ROM builders are in [src/](src/).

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
Mesen --enableStdout --testRunner src/benchmark_mesen.lua release/sluice-of-life-mmc5.nes
Mesen --enableStdout --testRunner src/test_route.lua release/sluice-of-life-mmc5.nes
```

The route test uses controller inputs to play through the six lamps, exit and restart. Both emulators measure completed viewport presentations per emulated second. The benchmark does not count repeated TV refreshes as new views.
