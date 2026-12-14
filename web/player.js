const screen = document.querySelector("#screen");
const cover = document.querySelector("#cover");
const play = document.querySelector("#play");
const pause = document.querySelector("#pause");
const status = document.querySelector("#status");
const romUrl = "release/sluice-09-live.nes";
let rom;
let player;
let running = false;
const held = new Map();

async function preload() {
  play.disabled = true;
  play.textContent = "Loading ROM…";
  try {
    const response = await fetch(romUrl);
    if (!response.ok) throw new Error("ROM download failed");
    rom = new Uint8Array(await response.arrayBuffer());
    play.textContent = "Play Sluice 09";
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
  if (!running || held.has(source)) return;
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
  pause.disabled = true;
  play.textContent = "Restart player";
  status.textContent = "The emulator stopped. Restart to try again.";
}

play.addEventListener("click", () => {
  if (!rom) {
    preload();
    return;
  }
  try {
    player = new jsnes.Browser({ container: screen, onError: fail });
    const keyboard = player.keyboard;
    document.removeEventListener("keydown", keyboard.handleKeyDown);
    document.removeEventListener("keyup", keyboard.handleKeyUp);
    document.removeEventListener("keypress", keyboard.handleKeyPress);
    player.loadROM(rom);
    running = true;
    cover.hidden = true;
    pause.disabled = false;
    pause.textContent = "Pause";
    status.textContent = "Press Enter or X at the NES title card.";
    screen.focus({ preventScroll: true });
  } catch {
    fail();
  }
});

pause.addEventListener("click", () => {
  if (running) {
    releaseAll();
    player.stop();
    running = false;
    pause.textContent = "Resume";
    status.textContent = "Paused.";
  } else {
    player.start();
    running = true;
    pause.textContent = "Pause";
    status.textContent = "Playing.";
    screen.focus({ preventScroll: true });
  }
});

const keys = {
  ArrowUp: "UP", ArrowDown: "DOWN", ArrowLeft: "LEFT", ArrowRight: "RIGHT",
  KeyX: "A", KeyZ: "B", Enter: "START", ShiftLeft: "SELECT", ShiftRight: "SELECT"
};
document.addEventListener("keydown", (event) => {
  if (!running || !Object.hasOwn(keys, event.code) || event.ctrlKey ||
      event.altKey || event.metaKey || event.target.closest?.("a, button")) return;
  event.preventDefault();
  hold(event.code, buttonsFor(keys[event.code]));
});
document.addEventListener("keyup", (event) => release(event.code));
window.addEventListener("blur", releaseAll);

document.querySelectorAll("[data-button]").forEach((button) => {
  button.addEventListener("pointerdown", (event) => {
    if (!running) return;
    button.setPointerCapture(event.pointerId);
    hold(event.pointerId, buttonsFor(button.dataset.button));
    button.setAttribute("data-held", "");
  });
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
    button.addEventListener(type, (event) => {
      release(event.pointerId);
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
