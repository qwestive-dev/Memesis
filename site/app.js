"use strict";

const $ = id => document.getElementById(id);
const create = (tag, text, className) => {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
};

let data, current = 0, timer = null, copyTimer = null;
const score = value => Number(value).toFixed(2);
const generation = n => String(n).padStart(3, "0");

function render(index) {
  current = Math.max(0, Math.min(index, data.history.length - 1));
  const row = data.history[current], genes = row.genes;
  $("generation-label").textContent = "GEN " + generation(row.generation);
  $("candidate-id").textContent = row.champion;
  $("robot").textContent = row.ascii;
  $("setup").textContent = genes.setup;
  $("punchline").textContent = genes.punchline;
  $("fitness").textContent = score(row.fitness) + " / 100";
  $("round").textContent = generation(row.generation) + " / " + generation(data.history.length);
  $("generation-slider").value = current + 1;
  $("slider-value").value = row.generation;
  $("previous").disabled = current === 0;
  $("next").disabled = current === data.history.length - 1;
  for (const [i, bar] of [...$("score-track").children].entries()) {
    bar.classList.toggle("selected", i === current);
  }
  $("traits").replaceChildren(...["eyes", "mouth", "pose", "persona"].map(key => {
    const item = create("div");
    item.append(create("dt", key), create("dd", genes[key] ?? "none"));
    return item;
  }));
  const fingerprint = row.genome_id;
  $("barcode").replaceChildren(...[...fingerprint.slice(0, 32)].flatMap(hex =>
    [...parseInt(hex, 16).toString(2).padStart(4, "0")].map(bit => create("span", undefined, bit === "1" ? "one" : ""))
  ));
  $("fingerprint").textContent = fingerprint;
  $("fingerprint").title = fingerprint;
  $("parents").textContent = "Parents: " + (row.parents.length ? row.parents.join(", ") : "none");
  $("copy-dna").textContent = "Copy";
}
function stop() {
  clearInterval(timer); timer = null;
  $("play").textContent = "Replay";
  $("play").setAttribute("aria-pressed", "false");
}
function play() {
  if (timer !== null) { stop(); return; }
  if (current === data.history.length - 1) render(0);
  $("play").textContent = "Pause";
  $("play").setAttribute("aria-pressed", "true");
  timer = setInterval(() => {
    if (current >= data.history.length - 1) { stop(); return; }
    render(current + 1);
    if (current === data.history.length - 1) stop();
  }, 550);
}
function worldCard(world) {
  const card = create("article", undefined, "panel world-card");
  const top = create("div", undefined, "panel-top");
  top.append(create("h3", "World " + world.world), create("span", score(world.fitness), "mono green"));
  const details = create("div", undefined, "world-details");
  const link = create("a", "DNA card ↗");
  link.href = "https://github.com/qwestive-dev/Memesis/blob/main/examples/dna/world-" + world.world + ".svg";
  details.append(create("p", world.migrations + " migrations · " + world.genome.persona), link);
  card.append(top, create("pre", world.ascii), create("p", world.genome.setup),
    create("strong", world.genome.punchline), details);
  return card;
}
async function start() {
  try {
    const response = await fetch("./data.json");
    if (!response.ok) throw new Error("Archive request failed");
    data = await response.json();
    if (!data.history.length) throw new Error("Archive is empty");
    $("generation-slider").max = data.history.length;
    $("score-track").replaceChildren(...data.history.map(row => {
      const bar = create("span", undefined, "score-bar");
      bar.style.height = Math.max(1, Math.min(100, row.fitness)) + "%";
      bar.title = "Gen " + row.generation + " · " + score(row.fitness);
      return bar;
    }));
    for (const key of ["generations", "candidates", "phenotypes", "genomes"]) {
      $("stat-" + key).textContent = data.statistics[key].toLocaleString("en-US");
    }
    $("worlds").replaceChildren(...data.worlds.map(worldCard));
    $("generation-slider").addEventListener("input", event => { stop(); render(Number(event.target.value) - 1); });
    $("previous").addEventListener("click", () => { stop(); render(current - 1); });
    $("next").addEventListener("click", () => { stop(); render(current + 1); });
    $("play").addEventListener("click", play);
    $("copy-dna").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(data.history[current].genome_id);
        $("copy-dna").textContent = "Copied";
      } catch {
        $("copy-dna").textContent = "Unavailable";
      }
      clearTimeout(copyTimer);
      copyTimer = setTimeout(() => { $("copy-dna").textContent = "Copy"; }, 1800);
    });
    render(data.history.length - 1);
    $("load-status").hidden = true;
    $("experiment").hidden = false;
  } catch (error) {
    $("load-status").textContent = "The recorded archive could not load. Refresh the page or view the source on GitHub.";
    console.error(error);
  }
}
start();
