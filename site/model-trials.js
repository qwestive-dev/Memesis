"use strict";

function setupModelTrials(trials) {
  const run = $("model-run"), round = $("model-round");
  if (!trials.length || !trials.some(t => t.rounds.length)) {
    $("model-empty").hidden = false;
    $("hero-run-label").textContent = "Recorded experiment";
    $("hero-run-score").textContent = "Seed 99";
    $("hero-run-detail").textContent = "Local genetic search · 100 generations";
    return;
  }
  trials = trials.filter(t => t.rounds.length);
  const latest = trials[0], latestRound = latest.rounds[latest.rounds.length - 1];
  $("hero-run-score").textContent = score(latestRound.candidates[0].score) + " / 100";
  $("hero-run-detail").textContent = "Model fitness · " + latest.rounds.length + " completed gen" + (latest.rounds.length === 1 ? "" : "s");
  $("model-content").hidden = false;
  let selected;
  run.replaceChildren(...trials.map((t, i) => {
    const option = create("option", (t.finished_at || "").slice(0, 10) + " / " + t.run_id + " · " + t.status);
    option.value = i;
    return option;
  }));
  function trial() { return trials[Number(run.value)]; }
  function generationRow() { return trial().rounds[Number(round.value)]; }
  function renderCandidate(index) {
    const t = trial(), g = generationRow(), c = g.candidates[index];
    selected = c;
    $("model-gen").textContent = "GEN " + generation(g.number);
    $("model-id").textContent = c.id;
    $("model-rank").textContent = c.id === g.champion ? "MODEL-SELECTED CHAMPION" : "RANK " + (index + 1);
    $("model-robot").textContent = c.ascii;
    $("model-persona").textContent = [c.genes.persona, c.genes.pose, c.origin].filter(Boolean).join(" · ");
    $("model-setup").textContent = c.genes.setup;
    $("model-punch").textContent = c.genes.punchline;
    $("model-score").textContent = score(c.score) + " / 100";
    $("model-reason").textContent = c.reason;
    $("model-components").replaceChildren(...Object.entries(c.components).map(([name, value]) => {
      const row = create("div", undefined, "model-component");
      const label = create("span", name), meter = create("meter"), number = create("strong", String(value));
      meter.min = 0; meter.max = 10; meter.value = value;
      meter.setAttribute("aria-label", name);
      row.append(label, meter, number);
      return row;
    }));
    [...$("model-population").children].forEach((button, i) => {
      button.classList.toggle("selected", index === i);
      button.setAttribute("aria-pressed", String(index === i));
    });
  }
  function renderRound() {
    const g = generationRow();
    $("model-population").replaceChildren(...g.candidates.map((c, i) => {
      const b = create("button", undefined, "model-candidate");
      b.type = "button";
      const heading = create("span", "#" + (i + 1) + " · " + score(c.score), "green mono");
      b.append(heading, create("pre", c.ascii), create("span", c.genes.punchline));
      b.addEventListener("click", () => renderCandidate(i));
      return b;
    }));
    renderCandidate(0);
  }
  function renderTrial() {
    const t = trial();
    round.replaceChildren(...t.rounds.map((g, i) => {
      const option = create("option", "GEN " + generation(g.number)); option.value = i; return option;
    }));
    round.value = t.rounds.length - 1;
    $("model-status").textContent = t.rounds.length + "/" + t.planned_generations + " generations · " + t.status;
    const metadata = [["Creator", t.creator], ["Judge", t.judge], ["Recorded responses", t.response_count],
      ["Trial ID", t.run_id], ["Verification", t.verification]];
    $("model-meta").replaceChildren(...metadata.flatMap(([label, value]) => [create("dt", label), create("dd", String(value))]));
    $("model-note").textContent = (t.note || "Recorded results, not a live stream.") + " Model scores are subjective.";
    renderRound();
  }
  run.addEventListener("change", renderTrial);
  round.addEventListener("change", renderRound);
  $("model-image").addEventListener("click", () => {
    if (selected) exportMeme({generation: generationRow().number, ascii: selected.ascii, genes: selected.genes, fitness: selected.score}, false, true);
  });
  renderTrial();
}
