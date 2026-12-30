const screen = document.querySelector("#screen");
const cover = document.querySelector("#cover");
const play = document.querySelector("#play");
const pause = document.querySelector("#pause");
const mute = document.querySelector("#mute");
const reset = document.querySelector("#reset");
const startRun = document.querySelector('[data-button="START"]');
const status = document.querySelector("#status");
const edition = new URLSearchParams(location.search).get("edition");
const fx = edition === "fx";
const requested = Number(new URLSearchParams(location.search).get("columns"));
const adaptiveFX = fx && new URLSearchParams(location.search).get("columns") === "adaptive";
const detail = new URLSearchParams(location.search).get("detail");
const widths = detail === "paired" ? [64,96,128] : [32,48,64,96,128,192,256];
const columnMode = new URLSearchParams(location.search).get("columns");
const vectorFX = fx && detail === "paired" && ["vector","vector-plus"].includes(columnMode);
const plusFX = vectorFX && columnMode === "vector-plus";
const turboFX = fx && detail === "turbo";
const depthFX = fx && detail === "depth";
const locked128 = depthFX || (fx && detail === "paired" && requested === 128);
const width = turboFX ? "adaptive" : vectorFX ? columnMode : locked128 ? "adaptive" : adaptiveFX ? "adaptive" : widths.includes(requested) ? requested : 96;
const experiment = edition === "packer" || fx;
const classic = edition === "classic3" || edition === "classic5";
const enhanced = classic || edition === "mmc5" || experiment;
const variants = new Map([
  ["64", ["web/fx-64.bin", "64 rows"]],
  ["uv", ["web/fx-uv.bin", "32 rows + textures"]],
  ["circuit", ["web/fx-circuit.bin", "Drawing circuit"]],
  ["turbo", ["web/fx-turbo.bin", "FX Turbo"]],
  ["depth", ["web/fx-depth.bin", "FX Depth"]],
  ["paired", ["web/fx-paired.bin", "Paired ray processors"]],
  ["step", ["web/fx-step.bin", "Hardware ray stepping"]],
  ["stream", ["web/fx-stream.bin", "Streaming drawing circuit"]],
  ["combined", ["web/fx-combined.bin", "64 rows + textures + both passes"]],
  ["visibility", ["web/fx-visibility.bin", "64 rows + textures + visibility"]],
  ["skip", ["web/fx-skip.bin", "64 rows + textures + deck skip"]],
  ["both", ["web/fx-both.bin", "64 rows + textures"]]
]);
const [fxPath, fxLabel] = variants.get(detail) || ["web/fx.bin", ""];
const classicRom = classic ? "release/sluice-of-life-mmc" + edition.slice(-1) + "-optimized.nes" : "";
const romPath = classic ? classicRom : fx ? fxPath : experiment ? "web/experimental-packer.bin" : enhanced
  ? "release/sluice-of-life-mmc5.nes"
  : "release/sluice-of-life.nes";
const romUrl = romPath + "?v=guide1";
if (enhanced) {
  document.querySelector("#edition").textContent = adaptiveFX ? "Adaptive FX · 30 FPS target" : fx ? "FX simulation · " + width + " rays" : experiment ? "Tile packer simulation" : "MMC5";
  if (fx && fxLabel) document.querySelector("#edition").textContent += " · " + fxLabel;
  if (classic) document.querySelector("#edition").textContent = "MMC" + edition.slice(-1) + " Optimized";
  if (turboFX) document.querySelector("#edition").textContent = "FX Turbo · 96 columns · 64 samples";
  if (vectorFX || locked128) document.querySelector("#edition").textContent =
    depthFX ? "FX Depth · 128 columns · 96 samples" : plusFX ? "Vector Plus · 256 columns · 128 rays" : vectorFX ? "Vector · 192 columns · 128 rays" : "Paired FX · 128 columns";

  if (!experiment) document.querySelector("#download").href = romUrl;
  else document.querySelector("#download").href = "release/sluice-of-life-mmc5.nes";
  document.querySelector("#download").textContent = classic ? "Download optimized MMC" + edition.slice(-1) + " ROM" : "Download MMC5 ROM";
}
const currentEdition = enhanced ? edition : "mmc3";
const editionLink = document.querySelector(`[data-edition="${currentEdition}"]`);
editionLink.setAttribute("aria-current", "page");
if (enhanced) {
  const reel = document.querySelector("#reel");
  if (classic) {
    reel.href = "media/classic-optimized.mp4";
    reel.textContent = "Watch the Classic Optimized comparison";
  } else if (fx) {
    const id = variants.has(detail) ? detail : adaptiveFX ? "fx" : "fx-" + width;
    reel.href = turboFX ? "media/fx-turbo.mp4" : depthFX ? "media/fx-depth.mp4" : plusFX ? "media/fx-vector-plus.mp4" : vectorFX || locked128 ? "media/fx-vector.mp4" : `media/builds/${id}/gameplay.mp4`;
    reel.textContent = turboFX ? "Watch the FX Turbo comparison" : depthFX ? "Watch the 64 vs. 96 sample comparison" : plusFX ? "Watch the 192 vs. 256 comparison" : vectorFX || locked128 ? "Watch the 128 vs. 192 comparison" : "Watch this build in action";
  } else {
    reel.href = experiment ? "media/packer-simulation.mp4" : "media/mmc5.mp4";
    reel.textContent = experiment ? "Watch the tile packer reel" : "Watch the MMC5 reel";
  }
  reel.href = reel.getAttribute("href") + "?v=guide1";
}
let rom;
let player;
let running = false;
let muted = false;
const bootStart = Symbol("start-on-boot");
const held = new Map();
let frames = 0;
const pendingRelease = new Set();

// A quick tap can start and finish between NES frames. Keep it down
// through two emulated frames even when the browser batches audio work.
function endTap(source) {
  const buttons = held.get(source);
  if (!buttons) return;
  if (frames >= buttons.until) release(source);
  else pendingRelease.add(source);
}

// Read the same title state and checkpoint bytes as the ROM capture tests.
const hints = [
  "Spillway · Go under the bridge, open the gate, then loop left onto the deck.",
  "Floodgate · Press Use (Z) to swing the gate clear, then walk through.",
  "Mirror · Spot the drone, move forward, then turn right for a direct shot.",
  "Lift · Turn slightly right and board. Press Use (Z), then tap Fire when B FIRE appears.",
  "Shutter · Close the window with Use (Z).",
  "Stairs · Walk forward down the steps. Turn around to climb back up."
];

const runHints = [
  "Bridge · Loop around the east ramp, then cross onto the deck.",
  "Floodgate · Follow the spillway down, open the gate and pass through.",
  "Mirror · Follow the yellow stripe west. Turn right down the ramp, then right again at the landing.",
  "Lift · Head north via the stairs, then west. Board the lift and press Use. Tap Fire when B FIRE appears.",
  "Shutter · Head north from the drone, then west to the window. Close it to power the lift.",
  "Stairs · Ride the lift back up, head north, then go east to the stairs and descend."
];

// The ROM stores an offset into the eight-character HUD strings in $D2.
const checkpointPrompts = {
  40: "Target in range. Fire now.",
  56: "Lift · Press Use to ride.",
  64: "Lift · Wait for B FIRE, then tap Fire.",
  112: "Mirror · Turn north down the west ramp. Follow the stripe to the landing.",
  120: "Mirror · Turn east at the landing, then right into the mirror corridor."
};

function showCheckpoint() {
  if (!running) return;
  const mem = player.nes.cpu.mem;
  if (adaptiveFX && !turboFX && !depthFX && player.nes.mmap.fxVisible) {
    const label = document.querySelector("#edition");
    const text = "Adaptive FX · " + player.nes.mmap.fxVisible + " rays" + (fxLabel ? " · " + fxLabel : "");
    if (label.textContent !== text) label.textContent = text;
  }
  const complete = mem[0xd1];
  const run = mem[0xd6];
  const next = document.querySelector('[data-button="SELECT"]');
  next.hidden = Boolean(run);
  startRun.textContent = mem[0xcb] === 2 ? "Retry" : "Start run";
  const prompt = checkpointPrompts[mem[0xd2]];
  const message = mem[0xcb] === 2
    ? complete === 63 ? (run && !mem[0xda] ? "All six lamps are lit. Walk through the opening at the foot of the stairs." : "All six goals complete.")
    : !run && complete & (1 << mem[0xa8]) ? "Lamp lit. Press N or tap Scenes for the next scene."
    : prompt || (run ? runHints : hints)[mem[0xa8]] || "Playing."
    : "Press Enter or Start run. To try a single encounter, press N or tap Scenes.";
  if (status.textContent !== message) status.textContent = message;
}
setInterval(showCheckpoint, 150);

async function preload() {
  play.disabled = true;
  play.textContent = "Loading ROM…";
  try {
    const response = await fetch(romUrl);
    if (!response.ok) throw new Error("ROM download failed");
    rom = new Uint8Array(await response.arrayBuffer());
    play.textContent = "Play with sound";
    status.textContent = "Keyboard, gamepad, or on-screen controls.";
  } catch {
    play.textContent = "Retry";
    status.textContent = "Could not load the ROM. Try again.";
  } finally {
    play.disabled = false;
  }
}

function buttonsFor(name) {
  return name.split(" ").map((key) => jsnes.Controller["BUTTON_" + key]);
}

function hold(source, buttons) {
  if (pendingRelease.has(source)) release(source);
  if (!running || held.has(source)) return;
  buttons.until = frames + 2;
  for (const button of buttons) {
    if (!Array.from(held.values()).some((set) => set.includes(button))) {
      player.nes.buttonDown(1, button);
    }
  }
  held.set(source, buttons);
}

function release(source) {
  const buttons = held.get(source);
  if (!buttons) return;
  pendingRelease.delete(source);
  held.delete(source);
  for (const button of buttons) {
    if (!Array.from(held.values()).some((set) => set.includes(button))) {
      player.nes.buttonUp(1, button);
    }
  }
}

function releaseAll() {
  for (const source of held.keys()) release(source);
  document.querySelectorAll("[data-held]").forEach((button) => {
    button.removeAttribute("data-held");
  });
}

function fail() {
  releaseAll();
  player?.destroy();
  player = undefined;
  running = false;
  cover.hidden = false;
  cover.classList.remove("paused");
  document.querySelector(".controller").hidden = true;
  document.querySelector(".player-tools").hidden = true;
  pause.disabled = mute.disabled = reset.disabled = true;
  play.textContent = "Restart player";
  status.textContent = "The emulator stopped. Restart to try again.";
}

// JSNES 3.1 can generate frames from audio underruns without painting them.
// Use one clock for both emulation and display, even in embedded browsers.
function installFrameClock(browser) {
  const timer = browser._frameTimer;
  browser._speakers.onBufferUnderrun = null;
  let interval;
  const period = 1000 / 60.098;
  timer.stop = () => {
    timer.running = false;
    clearInterval(interval);
  };
  timer.start = () => {
    timer.stop();
    timer.running = true;
    let next = performance.now();
    interval = setInterval(() => {
      const now = performance.now();
      if (now < next) return;
      next = Math.max(next, now - 2 * period);
      while (timer.running && next <= now) {
        timer.onGenerateFrame();
        next += period;
      }
      if (timer.running) timer.onWriteFrame();
    }, 8);
  };
}

function boot(startImmediately) {
  if (!rom) {
    preload();
    return;
  }
  try {
    releaseAll();
    player?.destroy();
    player = new jsnes.Browser({ container: screen, onError: fail });
    installFrameClock(player);
    const keyboard = player.keyboard;
    document.removeEventListener("keydown", keyboard.handleKeyDown);
    document.removeEventListener("keyup", keyboard.handleKeyUp);
    document.removeEventListener("keypress", keyboard.handleKeyPress);
    const nes = player.nes;
    const emitSample = nes.opts.onAudioSample;
    nes.opts.onAudioSample = (left, right) =>
      emitSample(muted ? 0 : left, muted ? 0 : right);
    const frame = nes.frame.bind(nes);
    let autoStart = startImmediately;
    nes.frame = () => {
      frame();
      frames++;
      if (autoStart && nes.cpu.mem[0xcb] === 1) {
        autoStart = false;
        hold(bootStart, buttonsFor("START"));
        endTap(bootStart);
      }
      for (const source of pendingRelease) endTap(source);
    };
    player.loadROM(rom);
    if (fx) installFX(nes,rom,width,6,locked128?128:0);
    else if (experiment) installPacker(nes);
    running = true;
    cover.hidden = true;
    cover.classList.remove("paused");
    document.querySelector(".controller").hidden = false;
    document.querySelector(".player-tools").hidden = false;
    pause.disabled = mute.disabled = reset.disabled = false;
    pause.textContent = "Pause";
    showCheckpoint();
    screen.focus({ preventScroll: true });
  } catch {
    fail();
  }
}
play.addEventListener("click", () => player ? togglePause() : boot(true));
reset.addEventListener("click", () => boot(false));
mute.addEventListener("click", () => {
  muted = !muted;
  mute.textContent = muted ? "Unmute" : "Mute";
  screen.focus({ preventScroll: true });
});

function togglePause() {
  if (!player) return;
  if (running) {
    releaseAll();
    player.stop();
    running = false;
    pause.textContent = "Resume";
    cover.classList.add("paused");
    cover.hidden = false;
    play.textContent = "Resume game";
    screen.focus({ preventScroll: true });
    status.textContent = "Paused. Choose Resume or press Esc to continue.";
  } else {
    cover.hidden = true;
    player.start();
    running = true;
    pause.textContent = "Pause";
    showCheckpoint();
    screen.focus({ preventScroll: true });
  }
}
pause.addEventListener("click", togglePause);

const keys = {
  ArrowUp: "UP", ArrowDown: "DOWN", ArrowLeft: "LEFT", ArrowRight: "RIGHT",
  KeyW: "UP", KeyS: "DOWN", KeyA: "LEFT", KeyD: "RIGHT", KeyE: "A",
  KeyN: "SELECT", Space: "B", KeyX: "B", KeyZ: "A", Enter: "START"
};
document.addEventListener("keydown", (event) => {
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  const enter = event.code === "Enter" && !event.target.closest?.("a, button");
  if (enter && !player && !play.disabled && !event.repeat) {
    event.preventDefault();
    play.click();
    return;
  }
  if (player && (event.code === "Escape" || (enter && (!running || player.nes.cpu.mem[0xcb] === 2)))) {
    if (event.repeat) return;
    event.preventDefault();
    togglePause();
    return;
  }
  if (!Object.hasOwn(keys, event.code)) return;
  if (event.target.closest?.("a, button") && ["Space", "Enter"].includes(event.code)) return;
  if (player && !running && !event.repeat) togglePause();
  if (!running) return;
  event.preventDefault();
  if (event.code === "KeyN" && player.nes.cpu.mem[0xd6]) return;
  hold(event.code, buttonsFor(keys[event.code]));
});
document.addEventListener("keyup", (event) => endTap(event.code));
window.addEventListener("blur", releaseAll);
document.addEventListener("visibilitychange", () => {
  if (document.hidden && running) togglePause();
});

document.querySelectorAll("[data-button]").forEach((button) => {
  button.addEventListener("pointerdown", (event) => {
    if (player && !running) togglePause();
    if (!running) return;
    event.preventDefault();
    screen.focus({ preventScroll: true });
    button.setPointerCapture(event.pointerId);
    hold(event.pointerId, buttonsFor(button.dataset.button));
    button.setAttribute("data-held", "");
  });
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
    button.addEventListener(type, (event) => {
      if (event.type === "pointercancel") release(event.pointerId);
      else endTap(event.pointerId);
      button.removeAttribute("data-held");
    });
  }
  button.addEventListener("click", (event) => {
    if (!running || event.detail !== 0) return;
    hold(button, buttonsFor(button.dataset.button));
    setTimeout(() => release(button), 180);
  });
});

new ResizeObserver(() => player?.fitInParent()).observe(screen);
preload();
