const test = require("node:test");
const assert = require("node:assert/strict");
const engine = require("../site/evolution.js");
const vocabulary = require("../site/records.json").browser_genes;
const create = seed => engine.create(seed, vocabulary);

test("seeded runs are deterministic and generate valid lineages", () => {
  const a = create(99), b = create(99), c = create(100);
  const seen = new Set();
  for (let n = 1; n <= 100; n++) {
    const round = a.step();
    assert.deepEqual(round, b.step());
    c.step();
    assert.equal(round.number, n);
    assert.equal(round.population.length, 8);
    assert.equal(round.champion, round.population[0]);
    assert.equal(new Set(round.population.map(x => JSON.stringify(x.genome))).size, 8);
    if (n > 1) assert.ok(round.population.some(x => x.id === a.history[n - 2].champion.id));
    for (const candidate of round.population) {
      assert.ok(candidate.score >= 0 && candidate.score <= 100);
      assert.equal(candidate.ascii, engine.phenotype(candidate.genome));
      assert.ok(candidate.parents.every(id => seen.has(id)));
    }
    round.population.forEach(x => seen.add(x.id));
  }
  assert.equal(seen.size, 701);
  assert.notDeepEqual(a.export(), c.export());
  assert.throws(() => a.step(), /limit/);
});

test("fitness changes when a caption has already appeared", () => {
  const g = create(3).step().champion.genome;
  assert.ok(engine.evaluate(g, []).score > engine.evaluate(g, [g.setup + " " + g.punchline]).score);
  assert.throws(() => create(-1), /Seed/);
});

test("lab controls wire a seeded run, stepping, pausing and exporting", () => {
  const fs = require("node:fs"), vm = require("node:vm");
  class Element {
    constructor() { this.children = []; this.listeners = {}; this.style = {}; }
    addEventListener(name, handler) { this.listeners[name] = handler; }
    setAttribute(key, value) { this[key] = value; }
    replaceChildren(...children) { this.children = children; }
    append(...children) { this.children.push(...children); }
    reportValidity() { return true; }
    click() { this.listeners.click?.(); }
  }
  const elements = new Map();
  const document = {getElementById(id) {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  }, createElement() { return new Element(); }};
  const el = id => document.getElementById(id);
  let timer, image;
  el("live-seed").value = "99";
  const context = vm.createContext({
    document, BrowserEvolution: engine, Blob, URL,
    setInterval(fn) { timer = fn; return 1; },
    clearInterval() { timer = null; }, setTimeout(fn) { fn(); },
    exportMeme(row, live) { image = {row, live}; }
  });
  vm.runInContext(fs.readFileSync(require.resolve("../site/live.js"), "utf8"), context);
  vm.runInContext("setupLive", context)(vocabulary);
  assert.equal(el("live-count").textContent, "1 / 100");
  assert.equal(el("live-population").children.length, 8);
  el("live-step").click();
  assert.equal(el("live-count").textContent, "2 / 100");
  el("live-play").click();
  timer();
  el("live-play").click();
  assert.equal(timer, null);
  assert.equal(el("live-count").textContent, "4 / 100");
  assert.equal(el("live-step").disabled, false);
  el("live-seed").value = "100";
  el("live-form").listeners.submit({preventDefault() {}});
  assert.equal(el("live-count").textContent, "1 / 100");
  el("live-image").click();
  assert.equal(image.row.generation, 1);
  assert.equal(image.live, true);
  el("live-export").click();
});
