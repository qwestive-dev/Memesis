"use strict";

function setupLive(vocabulary) {
  const element = id => document.getElementById(id);
  const display = (id, value) => { element(id).textContent = value; };
  let run, interval = null;

  function stop() {
    clearInterval(interval);
    interval = null;
    display("live-play", "▶ Run evolution");
    element("live-play").setAttribute("aria-pressed", "false");
    display("live-state", run?.history.length === 100 ? "Complete" : "Paused");
  }

  function render() {
    const g = run.history.at(-1), c = g.champion;
    display("live-gen", "GEN " + String(g.number).padStart(3, "0"));
    display("live-origin", c.id + " / " + (c.birth === g.number ? c.origin : "survivor"));
    display("live-robot", c.ascii);
    display("live-persona", c.genome.persona);
    display("live-setup", c.genome.setup);
    display("live-punch", c.genome.punchline);
    display("live-score", c.score.toFixed(2) + " / 100");
    display("live-count", g.number + " / 100");
    display("live-births", 8 + (g.number - 1) * 7);
    display("live-reason", "Strategy: " + g.reason);
    element("live-track").replaceChildren(...run.history.map(generation => {
      const bar = document.createElement("span");
      bar.className = "score-bar" + (generation === g ? " selected" : "");
      bar.style.height = generation.champion.score + "%";
      bar.title = "Generation " + generation.number + ": " + generation.champion.score.toFixed(2);
      return bar;
    }));
    element("live-population").replaceChildren(...g.population.map((candidate, index) => {
      const card = document.createElement("article");
      card.className = "live-candidate" + (index === 0 ? " winning" : "");
      const meta = document.createElement("div");
      meta.className = "candidate-meta";
      meta.textContent = (index === 0 ? "CHAMPION" : "#" + (index + 1)) + " · " + candidate.score.toFixed(2);
      const robot = document.createElement("pre"); robot.textContent = candidate.ascii;
      const setup = document.createElement("p"); setup.textContent = candidate.genome.setup;
      const punch = document.createElement("strong"); punch.textContent = candidate.genome.punchline;
      const lineage = document.createElement("small");
      lineage.textContent = (candidate.birth === g.number ? candidate.origin : "survivor") +
        (candidate.parents.length ? " · " + candidate.parents.join(", ") : "");
      card.append(meta, robot, setup, punch, lineage);
      return card;
    }));
    const complete = g.number === 100;
    element("live-step").disabled = complete || interval !== null;
    element("live-play").disabled = complete;
    if (complete) stop();
  }

  function step() {
    try {
      run.step();
      render();
    } catch (error) {
      stop();
      display("live-state", error.message);
    }
  }
  function reset() {
    stop();
    run = BrowserEvolution.create(Number(element("live-seed").value), vocabulary);
    step();
    display("live-state", "Ready");
  }
  element("live-form").addEventListener("submit", event => {
    event.preventDefault();
    if (!element("live-form").reportValidity()) return;
    reset();
  });
  element("live-step").addEventListener("click", step);
  element("live-play").addEventListener("click", () => {
    if (interval !== null) { stop(); render(); return; }
    interval = setInterval(step, 800);
    display("live-play", "Ⅱ Pause");
    element("live-play").setAttribute("aria-pressed", "true");
    display("live-state", "Running");
    element("live-step").disabled = true;
    step();
  });
  element("live-export").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(run.export(), null, 2)], {type: "application/json"});
    const url = URL.createObjectURL(blob), link = document.createElement("a");
    link.href = url;
    link.download = "mimbo-browser-" + run.seed + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  element("live-image").addEventListener("click", () => {
    const g = run.history.at(-1), c = g.champion;
    exportMeme({generation: g.number, genes: c.genome, ascii: c.ascii, fitness: c.score}, true);
  });
  reset();
}
