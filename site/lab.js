"use strict";

const $ = id => document.getElementById(id);
const create = (tag, text, className) => {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
};
const score = value => Number(value).toFixed(2);
const generation = n => String(n).padStart(3, "0");
const address = $("contract-address").textContent.trim();
let data, current = 0, timer = null, toastTimer = null, visibleArchive = 6, newest = true;
let inspectedGenome = "";

function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $("toast").hidden = true; }, 2200);
}

async function copy(value, message) {
  try {
    await navigator.clipboard.writeText(value);
  } catch {
    const field = create("textarea", value);
    field.value = value;
    field.setAttribute("readonly", "");
    field.style.position = "fixed";
    field.style.left = "-9999px";
    document.body.append(field);
    field.select();
    let copied = false;
    try { copied = document.execCommand("copy"); } catch {}
    field.remove();
    if (!copied) { toast("Copy unavailable. Select the text to copy it."); return false; }
  }
  toast(message);
  return true;
}
$("copy-address").addEventListener("click", async () => {
  if (await copy(address, "Contract address copied")) {
    $("address-action").textContent = "Copied";
    setTimeout(() => { $("address-action").textContent = "Copy"; }, 1500);
  }
});

function render(index) {
  current = Math.max(0, Math.min(index, data.history.length - 1));
  const row = data.history[current], genes = row.genes;
  $("generation-label").textContent = "GEN " + generation(row.generation);
  $("candidate-id").textContent = row.champion;
  $("robot").textContent = row.ascii;
  $("robot-origin").textContent = row.parents.length ? "Inherited genome" : "No local parents";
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
}
function stop() {
  clearInterval(timer);
  timer = null;
  $("play").textContent = "▶ Replay evolution";
  $("play").setAttribute("aria-pressed", "false");
}
function play() {
  if (timer !== null) { stop(); return; }
  if (current === data.history.length - 1) render(0);
  $("play").textContent = "Ⅱ Pause";
  $("play").setAttribute("aria-pressed", "true");
  timer = setInterval(() => {
    if (current >= data.history.length - 1) { stop(); return; }
    render(current + 1);
    if (current === data.history.length - 1) stop();
  }, 520);
}
function openGenome(row, world = false) {
  const genes = world ? row.genome : row.genes;
  $("dialog-title").textContent = world ? "World " + row.world + " / DNA" : "Generation " + generation(row.generation) + " / DNA";
  $("dialog-robot").textContent = row.ascii;
  $("dialog-caption").textContent = genes.setup + " " + genes.punchline;
  const entries = [
    ["Candidate", row.id || row.champion],
    ["Eyes", genes.eyes], ["Mouth", genes.mouth], ["Pose", genes.pose],
    ["Persona", genes.persona ?? "none"], ["Local fitness", score(row.fitness) + " / 100"],
    ["Parents", row.parents?.length ? row.parents.join(", ") : "none"],
  ];
  if (world) entries.push(["World seed", row.seed], ["Migrations received", row.migrations]);
  $("dialog-details").replaceChildren(...entries.flatMap(([label, value]) => [create("dt", label), create("dd", value)]));
  $("dialog-genome").textContent = row.genome_id;
  $("dialog-birth").textContent = row.birth_id;
  inspectedGenome = row.genome_id;
  $("dna-dialog").showModal();
}
function worldCard(world) {
  const card = create("article", undefined, "panel world-card");
  const top = create("div", undefined, "panel-top");
  top.append(create("h3", "World " + generation(world.world)), create("span", score(world.fitness) + " fitness", "mono green"));
  const details = create("div", undefined, "world-details");
  const button = create("button", "View DNA →", "text-button");
  button.type = "button";
  button.addEventListener("click", () => openGenome(world, true));
  details.append(create("span", world.migrations + " migrations · " + (world.genome.persona ?? "no persona")), button);
  card.append(top, create("pre", world.ascii), create("p", world.genome.setup),
    create("strong", world.genome.punchline), details);
  return card;
}

function archiveCard(row) {
  const button = create("button", undefined, "archive-card");
  button.type = "button";
  const meta = create("div", undefined, "archive-meta");
  meta.append(create("span", "GEN " + generation(row.generation)), create("span", score(row.fitness)));
  button.append(meta, create("pre", row.ascii), create("p", row.genes.setup), create("strong", row.genes.punchline));
  button.addEventListener("click", () => {
    stop();
    render(row.generation - 1);
    $("evolution").scrollIntoView({block: "start"});
    $("generation-slider").focus({preventScroll: true});
  });
  return button;
}
function renderArchive() {
  const words = $("archive-search").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  let rows = data.history.filter(row => {
    const haystack = [row.generation, row.champion, ...Object.values(row.genes)].join(" ").toLowerCase();
    return words.every(word => haystack.includes(word));
  });
  if (newest) rows = rows.slice().reverse();
  const visible = rows.slice(0, visibleArchive);
  $("archive-list").replaceChildren(...visible.map(archiveCard));
  $("archive-count").textContent = "Showing " + visible.length + " of " + rows.length + " generations";
  $("archive-more").hidden = visible.length >= rows.length;
  if (!visible.length) $("archive-list").append(create("p", "No matching captions.", "muted"));
}

// Export the currently displayed meme as a PNG, using the original ASCII and text.
function downloadMeme() {
  exportMeme(data.history[current]);
}

function exportMeme(row, live = false, model = false) {
  const canvas = create("canvas");
  const ctx = canvas.getContext("2d");
  if (!ctx) { toast("Image export is unavailable"); return; }
  canvas.width = 1000;
  const wrap = (text, font) => {
    ctx.font = font;
    const lines = [];
    let line = "";
    for (const word of text.split(/\s+/)) {
      const next = line ? line + " " + word : word;
      if (ctx.measureText(next).width <= 830) { line = next; continue; }
      if (line) lines.push(line);
      line = "";
      for (const char of word) {
        if (ctx.measureText(line + char).width > 830 && line) { lines.push(line); line = ""; }
        line += char;
      }
    }
    if (line) lines.push(line);
    return lines;
  };
  const setup = wrap(row.genes.setup, "26px monospace"), punch = wrap(row.genes.punchline, "bold 32px monospace");
  canvas.height = Math.max(740, 590 + (setup.length + punch.length) * 42);
  ctx.fillStyle = "#101310"; ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.strokeStyle = "#343d32"; ctx.lineWidth = 2; ctx.strokeRect(25,25,950,canvas.height-50);
  ctx.fillStyle = "#caff70"; ctx.font = "bold 26px monospace"; ctx.fillText("memesis / mimbo", 50, 72);
  ctx.fillStyle = "#9ca89a"; ctx.font = "18px monospace"; ctx.fillText("GEN " + generation(row.generation) + " / " + score(row.fitness) + (model ? " model fitness" : " local fitness"), 50, 103);
  ctx.textAlign = "center"; ctx.font = "bold 57px monospace"; ctx.fillStyle = "#caff70";
  row.ascii.split("\n").forEach((line, i) => ctx.fillText(line, 500, 175 + i * 68));
  ctx.beginPath(); ctx.moveTo(50,435); ctx.lineTo(950,435); ctx.stroke();
  let y = 490;
  ctx.font = "26px monospace"; ctx.fillStyle = "#bfcbbd";
  for (const line of setup) { ctx.fillText(line,500,y); y += 42; }
  ctx.font = "bold 32px monospace"; ctx.fillStyle = "#eef2ea"; y += 13;
  for (const line of punch) { ctx.fillText(line,500,y); y += 42; }
  ctx.font = "16px monospace"; ctx.fillStyle = "#9ca89a"; ctx.fillText(model ? "RECORDED MODEL JUDGMENT / NOT HUMAN HUMOR" : (live ? "BROWSER" : "RECORDED") + " LOCAL SEARCH / NOT A HUMOR SCORE",500,canvas.height-48);
  canvas.toBlob(blob => {
    if (!blob) { toast("Image export failed"); return; }
    const url = URL.createObjectURL(blob), link = create("a");
    link.href = url;
    link.download = (model ? "mimbo-model-gen-" : live ? "mimbo-browser-gen-" : "mimbo-gen-") + generation(row.generation) + ".png";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    toast("Meme image saved");
  }, "image/png");
}

async function start() {
  try {
    const response = await fetch("./records.json?v=6");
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
    $("copy-dna").addEventListener("click", () => copy(data.history[current].genome_id, "Genome fingerprint copied"));
    $("inspect-dna").addEventListener("click", () => { stop(); openGenome(data.history[current]); });
    $("copy-dialog-genome").addEventListener("click", () => copy(inspectedGenome, "Genome fingerprint copied"));
    $("close-dialog").addEventListener("click", () => $("dna-dialog").close());
    $("dna-dialog").addEventListener("click", event => { if (event.target === $("dna-dialog")) $("dna-dialog").close(); });
    $("download-meme").addEventListener("click", downloadMeme);
    $("archive-search").addEventListener("input", () => { visibleArchive = 6; renderArchive(); });
    $("archive-order").addEventListener("click", () => {
      newest = !newest;
      $("archive-order").textContent = newest ? "Newest first ↓" : "Oldest first ↑";
      visibleArchive = 6;
      renderArchive();
    });
    $("archive-more").addEventListener("click", () => { visibleArchive += 6; renderArchive(); });
    const synced = await syncPublishedTrials(data.model_trials || []);
    $("archive-sync-status").textContent = synced.synced ? "Published archive checked" : "Bundled archive";
    setupModelTrials(synced.trials);
    setupHabitat(synced.trials);
    setupMission(synced.trials, synced.synced);
    setupLive(data.browser_genes);
    render(data.history.length - 1);
    renderArchive();
    $("load-status").hidden = true;
    $("experiment").hidden = false;
  } catch (error) {
    $("load-status").textContent = "The recorded archive could not load. Please refresh the page.";
    console.error(error);
  }
}
start();
