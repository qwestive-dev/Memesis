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
  $("hero-run-detail").textContent = "Model fitness · " + latest.rounds.length + " completed gen" + (latest.rounds.length === 1 ? "" : "s") + " · " + latest.status;
  $("model-content").hidden = false;
  let selected;
  run.replaceChildren(...trials.map((t, i) => {
    const option = create("option", (t.finished_at || "").slice(0, 10) + " / " + t.run_id + " · " + t.status);
    option.value = i;
    return option;
  }));
  function trial() { return trials[Number(run.value)]; }
  function generationRow() { return trial().rounds[Number(round.value)]; }
  function findAncestor(id, before) {
    // Search backward so its last evaluation before the selected generation is shown.
    for (let i = before - 1; i >= 0; i--) {
      const row = trial().rounds[i], index = row.candidates.findIndex(c => c.id === id);
      if (index !== -1) return {candidate: row.candidates[index], index, roundIndex: i, number: row.number};
    }
    return null;
  }
  function renderLineage(c) {
    const roundIndex = Number(round.value);
    const parents = c.parents.map(id => findAncestor(id, roundIndex)).filter(Boolean);
    const previousAppearance = findAncestor(c.id, roundIndex);
    $("model-lineage-kind").textContent = previousAppearance ? "Retained candidate" : c.origin;
    $("model-parents").replaceChildren();
    $("model-mutations").replaceChildren();
    if (previousAppearance) {
      const button = ancestorButton(previousAppearance, "Previous appearance");
      $("model-parents").append(button);
      $("model-lineage-note").textContent = "Same candidate retained and judged again. Its score can change without a genetic mutation.";
      return;
    }
    if (!parents.length) {
      $("model-lineage-note").textContent = c.parents.length ? "Parents are not present in the available earlier generations." : "No recorded parents. This candidate entered the population independently.";
      return;
    }
    for (const parent of parents) $("model-parents").append(ancestorButton(parent, "Parent"));
    const fields = ["eyes", "mouth", "pose", "persona", "setup", "punchline"];
    for (const field of fields) {
      const old = [...new Set(parents.map(p => p.candidate.genes[field] ?? "—"))], current = c.genes[field] ?? "—";
      if (old.every(value => value === current)) continue;
      const detail = create("dd");
      detail.append(create("span", old.join(" / "), "muted"), create("span", "→ " + current, "green"));
      $("model-mutations").append(create("dt", field), detail);
    }
    $("model-lineage-note").textContent = "Changes relative to recorded parents. The model receives parent genomes and their prior judging feedback.";
  }
  function ancestorButton(parent, label) {
    const b = create("button", undefined, "model-parent");
    b.type = "button";
    b.append(create("span", label + " · GEN " + generation(parent.number), "muted mono"),
      create("pre", parent.candidate.ascii), create("strong", parent.candidate.id),
      create("span", parent.candidate.genes.punchline));
    b.addEventListener("click", () => { round.value = String(parent.roundIndex); renderRound(); renderCandidate(parent.index); });
    return b;
  }
  function renderTimeline() {
    const t = trial(), current = Number(round.value);
    const initial = t.rounds[0].candidates[0].score, latest = t.rounds[t.rounds.length - 1].candidates[0].score;
    const delta = latest - initial;
    $("model-progress-summary").textContent = t.rounds.length === 1 ? "1 recorded generation" :
      (delta >= 0 ? "+" : "") + score(delta) + " points · first to last";
    $("model-progress-note").textContent = t.rounds.length === 1 ? "More generations will appear when recorded." :
      "The same judge rates each round separately; score changes are not proof of human humor improvement.";
    $("model-timeline").replaceChildren(...t.rounds.map((g,i) => {
      const champion = g.candidates[0], b = create("button", undefined, "model-timeline-node");
      b.type = "button";
      const meter = create("meter");
      meter.min = 0; meter.max = 100; meter.value = champion.score;
      meter.setAttribute("aria-label", "Champion model fitness");
      b.append(create("span", "GEN " + generation(g.number), "mono muted"), meter,
        create("strong", score(champion.score) + " / 100", "green"),
        create("span", champion.id, "mono muted"));
      b.classList.toggle("selected", i === current);
      b.setAttribute("aria-pressed", String(i === current));
      b.addEventListener("click", () => { round.value = String(i); renderRound(); });
      return b;
    }));
  }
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
    renderLineage(c);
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
    renderTimeline();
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
    if (t.trigger) metadata.push(["Trigger", t.trigger === "schedule" ? "Scheduled batch" : "Manual run"]);
    if (t.resumed_from) metadata.push(["Inherited rounds", t.resumed_from.generations]);
    if (t.transport) metadata.push(["HTTP attempts (this batch)", t.transport.attempts_this_run]);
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
