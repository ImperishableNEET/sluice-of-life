# Sluice of Life

**IMPERISHABLE_NEET, 2026**

Sluice of Life is an experimental first-person NES raycaster demo inspired by Doom and Build Engine games.

**[Play MMC3](https://imperishableneet.github.io/sluice-of-life/)** · **[Play MMC5](https://imperishableneet.github.io/sluice-of-life/?edition=mmc5)** · **[Download the NES ROM](release/sluice-of-life.nes)** · **[Watch the 28-second showcase](media/mirror-first.mp4)** · [Benchmark data](benchmarks/adaptive-final.json)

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

[Play the textured edition](https://imperishableneet.github.io/sluice-of-life/?edition=mmc5) · [Download the MMC5 ROM](release/sluice-of-life-mmc5.nes)

| Spillway | Bridge deck | Floodgate |
| --- | --- | --- |
| ![Cyan ripples](media/mmc5-spillway-head.png) | ![Riveted deck](media/mmc5-on-the-bridge.png) | ![Red steel panels](media/mmc5-floodgate-shut.png) |

The MMC5 cartridge gives each 8×8 background tile its own palette and pattern bank. Water picks up ripples, metal gains seams and rivets, and less of the surrounding concrete takes on the bridge colour. The tile patterns repeat in screen space. Both editions use the same map, six objectives and 32/48-ray renderer.

The current builds averaged **10.64 fresh views/s on MMC3** and **9.88 on MMC5** in Mesen 2.1.1. The extra material work costs about 7% at the same ray counts. [Eight-pose results](benchmarks/mmc5.json)

[Watch side by side](media/mmc5-comparison.mp4) · [MMC5 gameplay](media/mmc5.mp4) · [Tile packer gameplay](media/packer-simulation.mp4)

Both JSNES captures start together and run at native speed. The comparison uses MMC5 audio and holds the simulation's final frame after it finishes.

### FX cartridge simulation

**[Play adaptive FX](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive)** · [Watch the 26-second run with active column count](media/fx-adaptive.mp4) · [Eight-pose benchmark](benchmarks/fx-adaptive.json)

Adaptive FX targets one new view every two NTSC refreshes. It starts at 96 columns, steps down after an expensive view and steps up after four consecutive views with enough estimated time for the next width. The simulation uses the same 10.74 MHz chip as the fixed versions, with three direction tables totaling 72 KiB. The video highlights the width of the displayed view.

| Pose | Columns | Fresh views/s |
| --- | ---: | ---: |
| Spillway head | 64 | 26.59 |
| Under the bridge | 96 | 30.05 |
| On the bridge | 64 | 24.53 |
| Floodgate shut | 128 | 30.05 |
| Floodgate open | 64 | 30.05 |
| Mirror and reflected drone | 64 | 30.05 |
| Lift at the upper dock | 96 | 30.05 |
| Window shutter | 64 | 30.05 |

The eight-pose mean was **28.93 FPS**. The lowest rate rose from 17.27 at fixed 96 columns to 24.53 on the bridge deck. The deck and spillway head still exceeded the time budget at the minimum width. To reproduce the adaptive run, use `SLUICE_FX=adaptive` in the capture command below.

#### Fixed widths

[Play at 96 columns](https://imperishableneet.github.io/sluice-of-life/?edition=fx) · [Compare three widths](media/fx-comparison.mp4) · [96-column run](media/fx-96.mp4) · [256-column run](media/fx-256.mp4)

What if a late NES cartridge ran the whole ray tracer? A second programmable CPU executes the game's renderer, including the bridge, gate, reflected rays and shot checks. The NES handles input, game logic, sound, HUD and frame swaps.

Choose a width to play. Each ray produces 32 vertical samples. At 256 columns each horizontal pixel gets its own ray. The room still uses one palette per 8×8 tile.

| Columns | Mean FPS | Slowest pose | Fastest pose |
| ---: | ---: | ---: | ---: |
| [32](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=32) | 56.04 | 43.43 | 60.10 |
| [48](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=48) | 47.49 | 31.16 | 60.10 |
| [64](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=64) | 39.59 | 24.53 | 58.79 |
| [96](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=96) | 28.67 | 17.27 | 44.19 |
| [128](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=128) | 22.50 | 13.25 | 35.22 |
| [192](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=192) | 15.73 | 9.04 | 25.25 |
| [256](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=256) | 12.10 | 6.85 | 19.66 |

[Eight poses and sample counts](benchmarks/fx.json). Each rate counts completed views per emulated second in JSNES 3.1.0 with the cartridge extension. The mean weights each pose equally. All widths passed the six lamps, exit and restart. The comparison starts each scene together, holds the last frame of shorter takes and uses 256-column audio. Movement follows renderer updates, so faster versions also traverse the room sooner.

#### Hardware assumptions

This hypothetical premium cartridge takes inspiration from Super FX. Its processor runs 6502-compatible code. The [Nintendo development manual](https://www.backoldgaming.com/data/medias/files/documents/book2.pdf#page=91) gives a 10.74 MHz precedent. The [model](web/fx.js) runs six chip cycles per NTSC host cycle. It counts CPU bus cycles, adds one wait cycle per vector ROM read and charges 32 cycles per column transfer plus 33 per tile for the dedicated tile circuit. The host fills a 256-byte mailbox and polls for completion. A vblank write selects the finished bank.

The estimate assumes private single-cycle program and data SRAM, a direction ROM, three independent display buffers (8 KiB of patterns and 512 palette bytes each), and logic selecting patterns by tile position. JSNES supplies those tiles through its mapper interface. Physical PPU fetch timing, memory contention, cost and power remain unverified. The experimental binary needs this player. The download button supplies the standard MMC5 ROM.

To reproduce a run after installing dependencies, use a POSIX shell from the repository root.

```sh
python src/build_showcase_finish.py --fx
SLUICE_FX=96 SLUICE_ROM="$PWD/build/fx.bin" node src/record_showcase.cjs build/chip96 final
```

### Tile packer simulation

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

The scene uses charcoal overhead, gray checker-patterned floors, directionally shaded concrete walls with a darker distance band, cyan water, amber bridge metal with a dark underside, and a red floodgate. The NES shares one three-colour palette plus black across each 16×16 background area. The amber bridge palette takes priority when it shares an area with water or the gate. Fine edges can pick up a neighbour's tint, so surface patterns and lightness carry detail inside each area. The game still uploads views over three vblanks.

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
