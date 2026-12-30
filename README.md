# Sluice of Life

**IMPERISHABLE_NEET, 2026**

Sluice of Life is an experimental first-person NES raycaster demo inspired by Doom and Build Engine games.

**[Play MMC3](https://imperishableneet.github.io/sluice-of-life/)** · **[Play MMC5](https://imperishableneet.github.io/sluice-of-life/?edition=mmc5)** · **[Download the NES ROM](release/sluice-of-life.nes)** · **[Watch the 28-second showcase](media/mirror-first.mp4)** · [Benchmark data](benchmarks/adaptive-final.json)

**[Compare all 28 configurations](https://imperishableneet.github.io/sluice-of-life/gallery.html)** · **[Watch the all-build reel](media/all-builds.mp4)** · [Play paired FX](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=paired)

Walk beneath a bridge, loop around and cross its deck, then use a working security mirror to spot a drone around a blind corner.

[![Sluice of Life NES title screen](media/controls.png)](https://imperishableneet.github.io/sluice-of-life/)

The two bridge views share the same position and heading at different elevations.

| Under the bridge | On the bridge |
| --- | --- |
| ![The lower spillway route underneath the bridge](media/under-bridge.png) | ![Looking down into the spillway from the deck](media/bridge-deck.png) |
| **Security mirror** | **Floodgate open** |
| ![A figure with a human face reflected in the security mirror](media/security-mirror.png) | ![The open floodgate and the passage beyond](media/floodgate-open.png) |

| West ramp | Lift ready | Firing window |
| --- | --- | --- |
| ![TURN N at the west end of the bridge](media/west-ramp.png) | ![A RIDE on the powered lift](media/lift-ready.png) | ![B FIRE during descent](media/lift-firing-slot.png) |

The west ramp now has a yellow guide stripe and turn prompts. The lift checks the platform boundary and shutter power before showing **A RIDE**. The browser player mirrors the HUD with longer directions.

## Build gallery

Choose a scene to compare the same view across four NES cartridges, the tile packer simulation and 23 FX configurations. Each configuration has eight native 256×240 screenshots and a gameplay video with the original sound.

[Compare the bridge deck](https://imperishableneet.github.io/sluice-of-life/gallery.html?scene=on-the-bridge) · [Compare the mirror](https://imperishableneet.github.io/sluice-of-life/gallery.html?scene=mirror-and-reflected-drone) · [Browse all builds on GitHub](media/builds/README.md)

The gallery, showcase and Classic Optimized, Vector, Depth and Turbo comparisons use the updated guide builds. The benchmark tables and earlier renderer experiments document the [previous release](https://github.com/ImperishableNEET/sluice-of-life/tree/c166b71). The new side-by-side clips align each encounter at its start and use the rightmost or lower-right build’s audio. The Turbo clip pairs Turbo with adaptive paired FX.

## Classic Optimized

[MMC3 Optimized](https://imperishableneet.github.io/sluice-of-life/?edition=classic3) · [MMC5 Optimized](https://imperishableneet.github.io/sluice-of-life/?edition=classic5) · [Comparison video](media/classic-optimized.mp4) · [Mesen measurements](benchmarks/classic-optimized.json)

The optimized NES cartridges use 16 or 18 independent rays in dense scenes and up to 32 when time permits. Four central rays preserve aiming detail. Both crossed the bridge above 15 fresh views per second in Mesen 2.1.1. The gallery captures use JSNES.

| Cartridge | Eight-pose mean FPS | Bridge crossing | Spillway descent | Full turns |
| --- | ---: | ---: | ---: | ---: |
| MMC3 | 10.64 | 7.81 | 10.73 | 10.13 |
| [MMC3 Optimized ROM](release/sluice-of-life-mmc3-optimized.nes) | 18.86 | 15.82 | 18.03 | 18.51 |
| MMC5 | 9.89 | 7.51 | 10.13 | 9.58 |
| [MMC5 Optimized ROM](release/sluice-of-life-mmc5-optimized.nes) | 18.28 | 15.02 | 17.01 | 17.95 |

Across 512 turning steps, 7 MMC3 views and 17 MMC5 views took more than four refreshes. Run [the pose and rotation script](src/benchmark_classic.lua) and [the movement script](src/test_route.lua) separately with Mesen's test runner.

| MMC3 Optimized | MMC5 Optimized |
| --- | --- |
| [![MMC3 Optimized on the bridge](media/builds/classic3/on-the-bridge.png)](media/builds/classic3/gameplay.mp4) | [![MMC5 Optimized on the bridge](media/builds/classic5/on-the-bridge.png)](media/builds/classic5/gameplay.mp4) |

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

#### FX 128, Vector, Depth and Turbo

All five modes use the simulated 10.74 MHz FX clock. FX 128 traces 128 rays. Vector and Vector Plus interpolate between those rays to draw 192 and 256 columns. Depth increases vertical detail to 96 samples. Turbo uses four parallel processors to draw 96 columns with 64 samples every refresh.

| Play | Columns × samples | Eight-pose mean FPS | Crossing | Descent | Full turns | Comparison |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [FX 128](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=128&detail=paired) | 128 × 64 | 30.05 | 30.05 | 30.05 | 29.73 | [Video](media/fx-vector.mp4) · [Data](benchmarks/fx-vector.json) |
| [Vector · 192 columns](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=vector&detail=paired) | 192 × 64 | 30.04 | 30.05 | 30.05 | 29.73 | [Video](media/fx-vector.mp4) · [Data](benchmarks/fx-vector.json) |
| [Vector Plus · 256 columns](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=vector-plus&detail=paired) | 256 × 64 | 30.01 | 30.05 | 30.05 | 29.73 | [Video](media/fx-vector-plus.mp4) · [Data](benchmarks/fx-vector-plus.json) |
| [FX Depth · 128 × 96](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=128&detail=depth) | 128 × 96 | 29.97 | 30.05 | 30.05 | 29.62 | [Video](media/fx-depth.mp4) · [Data](benchmarks/fx-depth.json) |
| [FX Turbo · 96 × 64](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=96&detail=turbo) | 96 × 64 | 60.10 | 60.10 | 60.10 | 60.10 | [Video](media/fx-turbo.mp4) · [Data](benchmarks/fx-turbo.json) |

Select a bridge view to watch that configuration in action.

| FX 128 | Vector | Vector Plus | Depth | Turbo |
| --- | --- | --- | --- | --- |
| [![FX 128 on the bridge](media/builds/fx128/on-the-bridge.png)](media/builds/fx128/gameplay.mp4) | [![Vector · 192 columns on the bridge](media/builds/vector/on-the-bridge.png)](media/builds/vector/gameplay.mp4) | [![Vector Plus · 256 columns on the bridge](media/builds/vector-plus/on-the-bridge.png)](media/builds/vector-plus/gameplay.mp4) | [![FX Depth · 128 × 96 on the bridge](media/builds/depth/on-the-bridge.png)](media/builds/depth/gameplay.mp4) | [![FX Turbo · 96 × 64 on the bridge](media/builds/turbo/on-the-bridge.png)](media/builds/turbo/gameplay.mp4) |

For the capture command below, set `SLUICE_ROTATIONS=1` and point `SLUICE_ROM` at the corresponding binary. Use `--paired` for FX 128 and both Vector modes. Set `SLUICE_FX=vector` or `SLUICE_FX=vector-plus` for interpolation. Build Depth with `--paired --rows 96` and Turbo with `--turbo`. For FX 128, Depth and Turbo use `SLUICE_FX=adaptive` with `SLUICE_LOCK_WIDTH=128` for FX 128 and Depth or `SLUICE_LOCK_WIDTH=96` for Turbo.

#### Paired ray processors

[Play paired FX](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=paired) · [Watch gameplay](media/builds/paired/gameplay.mp4) · [Watch the comparison](media/fx-paired.mp4) · [Benchmark data](benchmarks/fx-paired.json)

| Spillway head | Bridge deck | Reflected drone |
| --- | --- | --- |
| ![Paired FX at the spillway head](media/builds/paired/spillway-head.png) | ![Paired FX facing west across the bridge](media/builds/paired/on-the-bridge.png) | ![Paired FX showing the reflected drone](media/builds/paired/mirror-and-reflected-drone.png) |

The paired cartridge held **30.05 FPS with at least 96 rays** throughout the bridge crossing and spillway descent. Each processor runs at the same simulated 10.74 MHz as the single-processor build. The extra throughput comes from processing even and odd columns in parallel.

| Pose | Single rays | Paired rays | Single FPS at 96 rays | Paired FPS at 96 rays |
| --- | ---: | ---: | ---: | ---: |
| Spillway head | 64 | 96 | 20.94 | 30.05 |
| Under the bridge | 128 | 128 | 30.05 | 30.05 |
| On the bridge | 64 | 128 | 22.73 | 30.05 |
| Floodgate shut | 128 | 128 | 30.05 | 30.05 |
| Floodgate open | 96 | 128 | 30.05 | 30.05 |
| Mirror and reflected drone | 96 | 128 | 30.05 | 30.05 |
| Lift at the upper dock | 128 | 128 | 30.05 | 30.05 |
| Window shutter | 96 | 128 | 29.94 | 30.05 |
| Moving crossing | 64 | 96 | 22.26 | 30.05 |
| Moving descent | 64 | 96–128 | 25.76 | 30.05 |

The first two numeric columns show adaptive ray counts. Both adaptive builds averaged 30.05 FPS at all eight poses and on both routes. The paired build stayed at 96 rays for all ten crossing steps. It rose to 128 on the stationary deck and partway down the spillway. The last two columns show a separate run with both builds locked to 96 rays. This kept the two-refresh presentation floor and the standard 18-step bridge range.

The [model](web/fx.js) gives each processor private working memory, independent ROM reads and a drawing circuit. The shared tile converter waits for both processors to finish each group of columns. The simulation charges four clocks for dispatch and 32 for combining the results. It uses the later of the completed tile stream and the merged results as the finish time.

Both builds completed all six lamps, the exit and Retry. At 96 rays all 25 gameplay stills and all 11 crossing views matched. The tile and attribute checks matched across 288 deck views, 288 mirror views and 702 floodgate views. The video shows the adaptive builds with the displayed ray count above each view.

Build with `python src/build_showcase_finish.py --paired` and use the capture command below with `SLUICE_FX=adaptive` and `SLUICE_ROM` set to the absolute path to `build/paired.bin`. Set `SLUICE_LOCK_WIDTH=96` to repeat the constant-width test. Use `--ray-step` for the single-processor comparison.

#### Hardware ray stepping

[Play adaptive FX](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=step) · [Watch the comparison](media/fx-step.mp4) · [Benchmark data](benchmarks/fx-step.json)

The simulated cartridge held **30.05 FPS** across all eight poses, the moving bridge crossing and the spillway descent. Each new view arrived after two NTSC refreshes. Both builds use the same 10.74 MHz FX clock, 64 vertical samples, adaptive 64/96/128 rays and the standard 18-step bridge range.

| Pose | Streaming FPS | Ray stepping FPS | Streaming rays | Stepping rays |
| --- | ---: | ---: | ---: | ---: |
| Spillway head | 28.05 | 30.05 | 64 | 64 |
| Under the bridge | 30.05 | 30.05 | 96 | 128 |
| On the bridge | 29.83 | 30.05 | 64 | 64 |
| Floodgate shut | 30.05 | 30.05 | 128 | 128 |
| Floodgate open | 30.05 | 30.05 | 96 | 96 |
| Mirror and reflected drone | 30.05 | 30.05 | 96 | 96 |
| Lift at the upper dock | 30.05 | 30.05 | 128 | 128 |
| Window shutter | 30.05 | 30.05 | 64 | 96 |
| **Mean FPS** | **29.77** | **30.05** | | |
| Moving crossing | 28.62 | 30.05 | 64 | 64 |
| Moving descent | 30.05 | 30.05 | 64 | 64 |

The new build met the two-refresh deadline on all 1,080 stationary intervals, all ten crossing steps and all 15 steps down the spillway. The previous build missed it 18 times at the spillway head, twice on the deck and once during the crossing. The longest crossing gap fell from 49.92 to 33.28 ms. The first step appeared one refresh later, so both runs took 366 ms from input to the far end. At the optional 28-step range, looking along the deck averaged 29.90 FPS.

The [ray unit](web/fx.js) holds the 8.8 coordinates and direction for one column. The FX CPU still handles BSP decisions and reflection. The model charges port instructions plus 18 chip clocks to start a column, 10 to reload after a reflection and 7 per step. Ordinary steps add 5 clocks for the sample counter. The hidden deck path counts on exit. These are simulated timings in JSNES with the FX extension.

Both builds completed the six lamps, exit and Retry. All 11 crossing views and 4,506 fixed-width tile and attribute comparisons matched. Of the 31 gameplay stills, only the open shutter differed. The extra time allowed 96 rays there instead of 64. The video aligns scene starts and uses the ray stepping build's sound.

Rebuild with `python src/build_showcase_finish.py --ray-step` and run the capture below with `SLUICE_FX=adaptive` and `SLUICE_ROM` set to the absolute path to `build/step.bin`. The capture records presentation intervals for each pose, the crossing and the uninterrupted descent during the six-lamp run.

#### Column and texture circuit

[Play streaming FX](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=stream) · [Play blocking FX](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=circuit) · [Watch the comparison](media/fx-circuit.mp4) · [Benchmark data](benchmarks/fx-circuit.json)

Both circuits use the combined renderer at the same simulated 10.74 MHz. The FX CPU still traces the rays. The [drawing circuit](web/fx.js) fills solid runs, calculates texture coordinates and draws mapped wall and gate spans. The comparison shows the combined renderer and the streaming circuit at their own speeds with streaming audio.

| Pose | Combined FPS | Blocking FPS | Streaming FPS | Streaming rays |
| --- | ---: | ---: | ---: | ---: |
| Spillway head | 21.61 | 26.46 | 28.05 | 64 |
| Under the bridge | 30.05 | 30.05 | 30.05 | 96 |
| On the bridge | 23.77 | 27.82 | 29.83 | 64 |
| Floodgate shut | 30.05 | 30.05 | 30.05 | 128 |
| Floodgate open | 30.05 | 30.05 | 30.05 | 96 |
| Mirror and reflected drone | 28.15 | 30.05 | 30.05 | 96 |
| Lift at the upper dock | 30.05 | 30.05 | 30.05 | 128 |
| Window shutter | 26.69 | 30.05 | 30.05 | 64 |
| **Mean FPS** | **27.55** | **29.32** | **29.77** | |
| **Moving crossing FPS** | **23.11** | **27.32** | **28.62** | 64 |

The stream reached 30.05 FPS looking down the spillway from the deck. Facing along the deck, the benchmark averaged 29.83 FPS. The crossing took 366 ms from input to the far end. Nine of its ten steps took two refreshes each and one took three. The game advances movement with render updates. These timings come from one run per build.

The blocking circuit charges the CPU port instructions plus two setup clocks and one clock per solid sample. A texture command reads 14 descriptor bytes, uses two clocks per ROM read, eight for serial multiply-accumulate and one per SRAM write, plus setup and coordinate calculation. Streaming retains those costs and the 64-clock column transfer. Its independent tile unit starts each group of 16 tiles once all the samples for that group arrive. Each tile costs 49 clocks. The model assumes separate sample and display memory paths, and waits for the final group. Physical timing remains unverified.

All three passed the six lamps, exit and Retry. Both circuits matched all 11 crossing views and 1,566 fixed-width tests each, including 702 views covering all 13 gate angles. Adaptive gameplay stills can differ as the ray count changes. Rebuild with `python src/build_showcase_finish.py --circuit` or `--stream` and capture with `SLUICE_FX=adaptive`.

#### Combined bridge renderer

[Play the combined version](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=combined) · [Watch the four-way comparison](media/fx-combined.mp4) · [Full benchmark](benchmarks/fx-combined.json)

The combined build caches the bridge's upper and lower edges by depth once per view. It skips covered geometry along the initial stretch of each ray and returns to the ordinary tracer when the ray leaves the deck region. The visibility pass clips hidden spans before painting. The first combination reached 21.85 FPS on the deck. Caching the edges raised it to 23.77 FPS.

| Pose | Shaded | Ray skip | Visibility | Combined |
| --- | ---: | ---: | ---: | ---: |
| Spillway head | 21.69 | 21.83 | 21.61 | 21.61 |
| Under the bridge | 30.05 | 30.05 | 30.05 | 30.05 |
| On the bridge | 20.79 | 21.16 | 21.46 | 23.77 |
| Floodgate shut | 30.05 | 30.05 | 30.05 | 30.05 |
| Floodgate open | 30.05 | 30.05 | 30.05 | 30.05 |
| Mirror and reflected drone | 28.27 | 28.27 | 28.15 | 28.15 |
| Lift at the upper dock | 30.05 | 30.05 | 30.05 | 30.05 |
| Window shutter | 26.81 | 26.81 | 26.69 | 26.69 |
| **Mean FPS** | **27.22** | **27.28** | **27.26** | **27.55** |
| **Moving crossing FPS** | **20.03** | **20.72** | **20.03** | **23.11** |

All runs used the same 10.74 MHz FX simulation and adaptive 64/96/128 rays with 64 vertical samples. Every benchmark pose settled at 64 rays. The deck took 72,381 host cycles per view, down from 83,300. The separate downward view from the deck reached 29.90 FPS at the same 18-step range. Input to the far end of the crossing took 449 ms with both passes and 532 ms with the shaded reference. The game advances movement on render updates, so faster drawing also speeds up walking. Timings are from one run per build.

All four runs matched at 11 crossing positions and 31 captured stills and passed the six lamps, exit and Retry. The combined renderer also matched the shaded version in 2,940 deck views and five smaller sweeps of 288 views each across different widths and ranges. The video aligns encounter starts and uses the combined run's sound. To rebuild, use `--fx --rows 64 --texture --skip-hidden --visibility` and capture with `SLUICE_FX=adaptive`.

#### Visibility before painting

[Play the visibility experiment](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=visibility) · [Watch the comparison](media/fx-visibility.mp4) · [Measurements](benchmarks/fx-visibility.json)

The [visibility pass](src/fx_visibility.asm) checks the bridge slab against projected floor and wall spans. It skips fully covered floor strips, clips covered edges of terminal faces and paints the stripe and fascia in one pass. A wall split into two openings keeps its continuous texture run. Both builds use adaptive 64/96/128 rays and 64 vertical samples. All eight poses settled at 64 rays. The comparison uses the shaded renderer as its reference, with the earlier hidden-floor ray skip disabled.

| Pose | Shaded FPS | Visibility FPS | Shaded writes | Visibility writes |
| --- | ---: | ---: | ---: | ---: |
| Spillway head | 21.69 | 21.61 | 4,516 | 4,372 |
| Under the bridge | 30.05 | 30.05 | 4,096 | 4,096 |
| On the bridge | 20.79 | 21.46 | 5,004 | 4,299 |
| Floodgate shut | 30.05 | 30.05 | 4,096 | 4,096 |
| Floodgate open | 30.05 | 30.05 | 4,096 | 4,096 |
| Mirror and reflected drone | 28.27 | 28.15 | 4,772 | 4,772 |
| Lift at the upper dock | 30.05 | 30.05 | 4,435 | 4,435 |
| Window shutter | 26.81 | 26.69 | 4,224 | 4,224 |
| **Mean FPS** | **27.22** | **27.26** | | |

Writes count stores into the chip's working column per view, before tile conversion. The westbound crossing averaged 5,044.4 writes per view with the shaded renderer and 4,252.5 with visibility clipping. Mean render time fell from 86,973 to 83,796 host cycles. Both displayed 20.03 distinct positions per second and completed the crossing in 532.49 ms from input. These are single runs with the same timing method as the hidden-floor experiment below.

Both builds passed the six lamps, exit and restart. All 31 captured stills and 11 crossing views matched. Separate fixed-width comparisons matched 2,940 views on the deck and 378 from underneath. The video aligns scene starts and uses the visibility build's audio. Build with `--fx --rows 64 --texture --visibility` and capture with `SLUICE_FX=adaptive`.

#### Distance shading and hidden floors

[Watch the comparison](media/fx-hidden.mp4) · [Play the shaded renderer](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=both) · [Try the experimental skip](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=skip) · [Measurements](benchmarks/fx-hidden.json)

The projection page now drives the distance band. Masonry darkens after the sixteenth ray step, while steel retains its material colors. The experimental 64-row FX build chooses a separate loop on the bridge deck. It bypasses BSP classification and floor painting for covered samples, keeping the clipping edges, stripe and ceiling accurate. It returns to the normal tracer when a ray leaves the safe region.

| Adaptive textured FX | Shaded | Hidden floor skip |
| --- | ---: | ---: |
| Eight-pose mean FPS | 27.22 | 27.28 |
| Deck FPS | 20.79 | 21.16 |
| Full ray samples on deck | 848 | 712 |
| Moving crossing FPS | 20.03 | 20.72 |
| Input to first movement | 83.23 ms | 99.86 ms |
| Input to far end | 532.49 ms | 532.48 ms |

The crossing runs west from x=211 to 181 at y=73. FPS uses ten intervals between eleven distinct positions, starting at the last view at x=211. Both versions matched at every position, across 31 captured stills and in a separate 2,940-view fixed-width deck sweep. These are single-run timing results. The first movement arrived one refresh later with the skip. The video aligns scene starts and uses the skip build's sound.

Build with `--fx --rows 64 --texture` and add `--skip-hidden` for the experimental loop. Set `SLUICE_FX=adaptive` for both captures. The earlier comparison videos and FX benchmarks below document the versions before the shading correction.

#### Vertical detail and texture mapping

[Watch all four at 96 columns](media/fx-detail.mp4) · [Watch adaptive widths](media/fx-detail-adaptive.mp4) · [All measurements](benchmarks/fx-detail.json)

Play [64 rows](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=64), [mapped surfaces](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=uv) or [both](https://imperishableneet.github.io/sluice-of-life/?edition=fx&columns=adaptive&detail=both). Replace `columns=adaptive` with `columns=96` to match the fixed-width video.

At 96 rays the chip has the same horizontal workload in each test. Values are fresh views per emulated second. Each take runs at its own speed. Scene cuts align the starts of encounters, with holds or cuts at the ends. Audio follows the combined version.

| Pose | 32 rows | 64 rows | 32 + textures | 64 + textures |
| --- | ---: | ---: | ---: | ---: |
| Spillway head | 18.67 | 16.29 | 17.53 | 15.20 |
| Under the bridge | 32.58 | 25.44 | 29.04 | 22.82 |
| On the bridge | 17.27 | 15.14 | 16.58 | 14.56 |
| Floodgate shut | 44.19 | 30.83 | 38.00 | 27.48 |
| Floodgate open | 29.49 | 23.91 | 26.46 | 21.46 |
| Mirror and reflected drone | 28.14 | 22.37 | 25.12 | 19.96 |
| Lift at the upper dock | 34.25 | 25.69 | 29.38 | 21.92 |
| Window shutter | 24.80 | 21.40 | 22.51 | 18.97 |
| **96-column mean** | **28.67** | **22.63** | **25.58** | **20.30** |
| **Adaptive mean** | **28.93** | **28.15** | **28.63** | **27.24** |

The adaptive versions with 64 rows settled at 64 rays for every benchmark pose. The combined version hit 30.05 FPS at four poses and dropped to 20.79 on the bridge. Each configuration passed the six lamps, exit and restart.

The 64-row projection samples every two scanlines, doubling the size of each column transfer. The tile circuit reads four samples per tile column instead of two. [Software texture mapping](src/uv.asm) uses 16×16 masonry and steel patterns stored in cartridge ROM. A ray hit supplies the horizontal coordinate. Eye height, pitch and depth determine the vertical coordinate and step. Wall crossings use a quantized correction for overshoot. During the swing, the gate uses the sampled hit projected onto the hinge axis. Coarse steps can cause shimmer, particularly near corners and during rotation. The bridge and water retain their existing screen-space patterns.

The 10.74 MHz model counts the mapping instructions, an extra wait cycle for each texture or lookup ROM read and the larger transfers. No texture hardware was added. Rebuild with `--fx --rows 64`, `--fx --texture` or both flags. Run `python src/test_uv.py` for the wall and gate coordinate checks. To reproduce the videos, use the capture command below with the four matching binaries and output folders `build/fbase`, `build/f64`, `build/fuv32`, `build/fuv64` for fixed 96. Repeat with `SLUICE_FX=adaptive` and change the folder prefix from `f` to `d`. Run `python src/compare_detail.py C:/Windows/Fonts/consolab.ttf` with FFmpeg on PATH or supply a local monospace font.

#### Fixed widths

[Play at 96 columns](https://imperishableneet.github.io/sluice-of-life/?edition=fx) · [Compare three widths](media/fx-comparison.mp4) · [96-column run](media/fx-96.mp4) · [256-column run](media/fx-256.mp4)

What if a late NES cartridge ran the whole ray tracer? A second programmable CPU executes the game's renderer, including the bridge, gate, reflected rays and shot checks. The NES handles input, game logic, sound, HUD and frame swaps.

Choose a width to play. The original FX builds below produce 32 vertical samples per ray. At 256 columns each horizontal pixel gets its own ray. The room still uses one palette per 8×8 tile.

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
| Start the game | Enter | Start run | Start |
| Open Scene Select at the title screen | N | Scenes | Select |
| Move and turn | WASD or arrow keys | D-pad | D-pad |
| Fire | Space or X | Fire | B |
| Use nearby gate, shutter, or lift | E or Z | Use | A |
| Restart the game or retry a scene | Retry button | Retry | Start |
| Next scene in Scene Select | N | Scenes | Select |

The browser also supports gamepads. Esc pauses or resumes the game. Reset to title returns to the title screen.

## Light all six lamps

Explore the facility and get its machinery working. Light all six lamps to open the exit, then walk through to finish. The counter below the lamps shows how many are lit. Scene Select lets you revisit individual encounters. Cleared lamps stay lit as you retry or switch scenes.

After crossing the bridge, follow the yellow stripe west. Turn right down the ramp at **TURN N**, then right again at **TURN E**. The mirror corridor is on your right.

Close the shutter to power the lift. **TO LIFT** means you still need to board. Once **A RIDE** appears, press Use and wait for **B FIRE** during the descent. Tap Fire when the target is in range.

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
python src/build_showcase_finish.py --classic-optimized
python src/build_showcase_finish.py --classic-optimized --mmc5
```

The builders write the four cartridges to `build/`. All four ROMs and their SHA-256 checksums are in [release/](release/). The assembly files and Python ROM builders are in [src/](src/).

## Reproduce the capture and benchmark

Use Node.js 22 or later. Run these commands from the repository root:

```sh
npm ci
npm run capture
```

The JSNES script follows the showcase route, checks the room mechanics, and records the eight stationary benchmark poses. It writes raw RGB video, 48 kHz stereo PCM, frame markers, and measurements to `capture/`. Allow roughly 400 MB for the raw capture. Set `SLUICE_ROM` to an absolute path to benchmark a different local build.

To regenerate the gallery, install FFmpeg and the Python dependencies, then run `python src/gallery.py --capture`. This records the eight views and gameplay for each configuration and verifies the six lamps, exit and Retry. The temporary captures require about 9 GB. To export a single build, append its ID from the [gallery manifest](media/builds/gallery.json).

For cycle-timed measurements, configure an NES controller on port 1 in Mesen 2.1.1 and run the headless Lua benchmark with the NTSC ROM.

```sh
Mesen --enableStdout --testRunner src/benchmark_mesen.lua release/sluice-of-life.nes
Mesen --enableStdout --testRunner src/benchmark_mesen.lua release/sluice-of-life-mmc5.nes
Mesen --enableStdout --testRunner src/test_route.lua release/sluice-of-life-mmc5.nes
```

The route test uses controller inputs to play through the six lamps, exit and restart. Both emulators measure completed viewport presentations per emulated second. The benchmark does not count repeated TV refreshes as new views.

## License

The [MIT License](LICENSE) covers ImperishableNEET's original game and browser code, graphics, audio, ROMs, documentation, screenshots, and videos. Third-party components retain their own licenses.

The browser player bundles the upstream JSNES 3.1.0 distribution under the [Apache License 2.0](web/vendor/JSNES-LICENSE.txt).
