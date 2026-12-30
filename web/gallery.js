const picker = document.querySelector("#pose");
const status = document.querySelector("#status");
const container = document.querySelector("#builds");

function link(text, href) {
  const a = document.createElement("a");
  a.textContent = text;
  a.href = href;
  return a;
}

function addGroup(title, builds) {
  const group = document.createElement("div");
  group.className = "group";
  const heading = document.createElement("h2");
  heading.textContent = title;
  const grid = document.createElement("div");
  grid.className = "grid";
  for (const build of builds) {
    const card = document.createElement("article");
    const name = document.createElement("h3");
    name.textContent = build.name;
    const shot = link("", "");
    const image = document.createElement("img");
    image.loading = "lazy";
    image.width = 256;
    image.height = 240;
    shot.append(image);
    const actions = document.createElement("div");
    actions.className = "actions";
    actions.append(link("Play", build.play), link("Gameplay video", `media/builds/${build.id}/gameplay.mp4?v=guide1`));
    card.append(shot, name, actions);
    grid.append(card);
    const show = () => {
      const scene = picker.selectedOptions[0].text;
      const file = `media/builds/${build.id}/${picker.value}.png`;
      image.alt = `${build.name} · ${scene}`;
      image.src = file + "?v=guide1";
      shot.href = image.src;
    };
    show();
    picker.addEventListener("change", show);
  }
  group.append(heading, grid);
  container.append(group);
}

async function loadGallery() {
  const response = await fetch("media/builds/gallery.json?v=guide1");
  if (!response.ok) throw Error("Gallery unavailable");
  const { poses, builds } = await response.json();
  for (const pose of poses) picker.add(new Option(pose, pose.toLowerCase().replaceAll(" ", "-")));
  const requested = new URLSearchParams(location.search).get("scene");
  picker.value = Array.from(picker.options).some(option => option.value === requested) ? requested : "on-the-bridge";
  addGroup("NES cartridges", builds.filter(b => b.binary.endsWith(".nes")));
  addGroup("FX resolution and speed experiments", builds.filter(b => ["fx128","vector","vector-plus","depth","turbo"].includes(b.id)));
  addGroup("Tile packer simulation", builds.filter(b => b.id === "packer"));
  addGroup("Adaptive FX simulations", builds.filter(b => b.play.includes("columns=adaptive")));
  addGroup("Original FX simulation at fixed widths", builds.filter(b => b.id.startsWith("fx-")));
  picker.disabled = false;
  status.hidden = true;
}

loadGallery().catch(() => {
  status.textContent = "Could not load the gallery. ";
  status.append(link("Browse the files on GitHub", "https://github.com/ImperishableNEET/sluice-of-life/tree/main/media/builds"));
});
