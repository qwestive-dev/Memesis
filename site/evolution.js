"use strict";

// Standalone browser search. Fitness follows the Python local engine;
// the random stream is browser-specific, not a replay of Python's RNG.
const BrowserEvolution = (() => {
  function random(seed) {
    let state = seed >>> 0;
    return () => {
      state = (state + 0x6D2B79F5) >>> 0;
      let t = Math.imul(state ^ (state >>> 15), 1 | state);
      t ^= t + Math.imul(t ^ (t >>> 7), 61 | t);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const words = s => new Set(s.toLowerCase().match(/[a-z0-9]+/g) || []);
  const overlap = (a, b) => {
    const union = new Set([...a, ...b]);
    return union.size ? [...a].filter(w => b.has(w)).length / union.size : 1;
  };
  const caption = g => g.setup + " " + g.punchline;
  const round = (n, digits) => Number(n.toFixed(digits));

  function evaluate(g, archive) {
    const text = caption(g);
    const novelty = 1 - Math.max(0, ...archive.map(s => overlap(words(text), words(s))));
    const brevity = Math.max(0, 1 - Math.abs(text.length - 92) / 150);
    const contrast = 1 - overlap(words(g.setup), words(g.punchline));
    const balance = Math.max(0, 1 - Math.abs(g.setup.length - g.punchline.length) / 110);
    const identity = g.setup.toLowerCase().startsWith("mimbo") ? 1 : 0;
    const score = round(100 * (.33 * novelty + .22 * brevity + .20 * contrast + .15 * balance + .10 * identity), 4);
    return {score, components: {novelty, brevity, contrast, balance, identity}};
  }

  function phenotype(g) {
    const arms = {
      neutral: [" /", "\\ "], "hands-up": [" \\", "/ "], thinking: [" /", "? "],
      running: ["  ", "\\ "], shrug: [" ?", "? "], waving: [" /", "\\*"],
      slumped: ["  ", "  "], pointing: [" /", "->"]
    }[g.pose];
    return ["  [___]  ", "  |" + g.eyes + "|  ", arms[0] + "|" + g.mouth + "|" + arms[1],
      g.pose === "running" ? " /  >  " : "  / \\  "].join("\n");
  }

  function create(seed, vocabulary) {
    if (!Number.isSafeInteger(seed) || seed < 0 || seed > 4294967295) {
      throw new Error("Seed must be an integer from 0 to 4294967295.");
    }
    const keys = Object.keys(vocabulary);
    const rng = random(seed);
    const pick = options => options[Math.floor(rng() * options.length)];
    const history = [];
    const fresh = () => Object.fromEntries(keys.map(key => [key, pick(vocabulary[key])]));
    const mutate = (g, strength) => {
      const child = {...g};
      const available = [...keys];
      for (let i = 0; i < strength; i++) {
        const key = available.splice(Math.floor(rng() * available.length), 1)[0];
        child[key] = pick(vocabulary[key].filter(value => value !== g[key]));
      }
      return child;
    };
    const cross = (a, b) => Object.fromEntries(keys.map(key => [key, pick([a[key], b[key]])]));

    function step() {
      if (history.length >= 100) throw new Error("100-generation limit reached.");
      const n = history.length + 1, previous = history.at(-1);
      const population = previous ? [{...previous.champion}] : [];
      const seen = new Set(population.map(c => JSON.stringify(c.genome)));
      const stalled = history.length >= 3 && history.slice(-3).every(g => g.champion.id === previous.champion.id);
      const reset = n % 25 === 0;
      const freshSlots = !previous || reset ? 7 : stalled ? 4 : 1;
      const strength = stalled || reset ? 3 : 2;
      while (population.length < 8) {
        const slot = population.length;
        let origin = !previous || slot >= 8 - freshSlots ? "fresh" : slot === 8 - freshSlots - 1 ? "crossover" : "mutation";
        let parents = origin === "fresh" ? [] : origin === "mutation" ? [previous.champion] : previous.population.slice(0, 2);
        let genome;
        for (let attempt = 0; attempt < 50; attempt++) {
          if (attempt === 30) { origin = "fresh"; parents = []; }
          genome = origin === "fresh" ? fresh() : origin === "mutation" ? mutate(parents[0].genome, strength) : cross(parents[0].genome, parents[1].genome);
          if (!seen.has(JSON.stringify(genome))) break;
          if (attempt === 49) throw new Error("Could not find a distinct genome.");
        }
        seen.add(JSON.stringify(genome));
        population.push({id: "web-" + String(n).padStart(3, "0") + "-" + slot, birth: n, origin,
          parents: parents.map(p => p.id), genome, ascii: phenotype(genome)});
      }
      const archive = history.map(g => caption(g.champion.genome));
      const ranked = population.map(c => ({...c, ...evaluate(c.genome, archive)}))
        .sort((a, b) => b.score - a.score || a.id.localeCompare(b.id));
      const generation = {number: n, population: ranked, champion: ranked[0],
        reason: !previous ? "initial population" : reset ? "diversity reset" : stalled ? "stagnation response" : "normal exploration"};
      history.push(generation);
      return generation;
    }
    return {seed, history, step, export: () => ({engine: "browser-v1", seed, fitness: "local textual heuristic, not model judging", history})};
  }
  return {create, evaluate, phenotype};
})();

if (typeof module !== "undefined") module.exports = BrowserEvolution;
