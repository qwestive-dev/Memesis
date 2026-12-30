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

test("external trial explorer preserves real rankings, state and export labels", () => {
  const fs = require("node:fs"), vm = require("node:vm");
  class Element {
    constructor(tag) { this.tag = tag; this.children = []; this.listeners = {}; this.classList = {toggle() {}}; }
    addEventListener(name, handler) { this.listeners[name] = handler; }
    setAttribute(key, value) { this[key] = value; }
    replaceChildren(...children) { this.children = children; if (this.tag === "select") this.value = children[0]?.value ?? ""; }
    append(...children) { this.children.push(...children); }
    click() { this.listeners.click?.(); }
  }
  const elements = new Map(), el = id => {
    if (!elements.has(id)) elements.set(id, new Element(["model-run","model-round"].includes(id) ? "select" : "div"));
    return elements.get(id);
  };
  let exported;
  const context = vm.createContext({
    $: el, create(tag, text) { const e = new Element(tag); e.textContent = text; return e; },
    score: n => n.toFixed(2), generation: n => String(n).padStart(3,"0"),
    exportMeme(row, live, model) { exported = {row, live, model}; }
  });
  vm.runInContext(fs.readFileSync(require.resolve("../site/model-trials.js"),"utf8"),context);
  const setup = vm.runInContext("setupModelTrials",context);
  const partial = require("../site/records.json").model_trials.find(t => t.run_id === "52637686405");
  setup([partial]);
  assert.equal(el("model-score").textContent,"67.00 / 100");
  assert.equal(el("model-status").textContent,"1/2 generations · incomplete");
  assert.equal(el("model-population").children.length,6);
  assert.equal(el("model-components").children.length,5);
  el("model-population").children[1].click();
  assert.equal(el("model-score").textContent,"61.50 / 100");
  el("model-image").click();
  assert.equal(exported.row.fitness,61.5);
  assert.equal(exported.model,true);
  assert.equal(exported.live,false);
  const complete = require("../site/records.json").model_trials.find(t => t.run_id === "52644148009");
  setup([complete, partial]);
  assert.equal(el("model-score").textContent,"66.00 / 100");
  assert.equal(el("model-timeline").children.length,2);
  assert.equal(el("model-progress-summary").textContent,"+2.00 points · first to last");
  assert.equal(el("model-lineage-kind").textContent,"mutation");
  assert.equal(el("model-parents").children.length,1);
  assert.ok(el("model-mutations").children.length > 0);
  el("model-parents").children[0].click();
  assert.equal(el("model-score").textContent,"64.00 / 100");
  assert.equal(el("model-id").textContent,"mimbo-00001-00");
  assert.equal(el("model-parents").children.length,0);
  el("model-timeline").children[1].click();
  assert.equal(el("model-score").textContent,"66.00 / 100");
});

test("habitat replay renders real trial, arena and export without model requests", () => {
  const fs=require("node:fs"),vm=require("node:vm"),elements=new Map();
  class E {
    constructor(){this.children=[];this.listeners={};this.classes=new Set();this.classList={toggle:(x,on)=>on?this.classes.add(x):this.classes.delete(x),add:x=>this.classes.add(x),remove:x=>this.classes.delete(x)}}
    replaceChildren(...children){this.children=children;}
    append(...children){this.children.push(...children);}
    addEventListener(name,fn){this.listeners[name]=fn;}
    setAttribute(k,v){this[k]=v;}
    click(){this.listeners.click?.();}
  }
  const el=id=>{if(!elements.has(id))elements.set(id,new E());return elements.get(id);};
  let tick,reveal,exported;
  const context=vm.createContext({$:el,create(_,text){const e=new E();e.textContent=text;return e;},score:n=>n.toFixed(2),generation:n=>String(n).padStart(3,"0"),
    window:{matchMedia:()=>({matches:false})},setInterval:fn=>{tick=fn;return 1;},clearInterval:()=>{tick=null;},setTimeout:fn=>{reveal=fn;return 2;},clearTimeout:()=>{reveal=null;},
    exportMeme:(row,live,model)=>{exported={row,live,model};}});
  vm.runInContext(fs.readFileSync(require.resolve("../site/habitat.js"),"utf8"),context);
  const trials=require("../site/records.json").model_trials;
  vm.runInContext("setupHabitat",context)(trials);
  const latest=trials[0], last=latest.rounds.at(-1);
  assert.equal(el("hab-score").textContent,last.candidates[0].score.toFixed(2)+" / 100");
  assert.equal(el("hab-frame").textContent,latest.rounds.length+" / "+latest.rounds.length+" · "+latest.status);
  assert.equal(el("hab-total-rounds").textContent,trials.reduce((sum,t)=>sum+t.rounds.length,0));
  el("hab-trial").value=String(trials.findIndex(t=>t.run_id==="52644629411"));el("hab-trial").listeners.change();
  assert.equal(el("hab-score").textContent,"68.00 / 100");
  assert.equal(el("arena-cards").children.length,6);
  el("hab-prev").click();assert.equal(el("hab-score").textContent,"62.00 / 100");
  el("hab-play").click();assert.equal(el("hab-score").textContent,"59.50 / 100");
  tick();tick();assert.equal(el("hab-score").textContent,"68.00 / 100");
  tick();assert.equal(tick,null);
  el("hab-roam").click();assert.ok(el("hab-stage").classes.has("roaming"));
  el("hab-motion").click();assert.ok(el("hab-stage").classes.has("motion-paused"));
  el("hab-motion").click();
  el("arena-reveal").click();assert.ok(el("arena-cards").classes.has("verdict-hidden"));
  reveal();assert.ok(!el("arena-cards").classes.has("verdict-hidden"));
  el("hab-save").click();assert.equal(exported.row.fitness,68);assert.equal(exported.model,true);
  el("hab-trial").value=String(trials.findIndex(t=>t.run_id==="52644148009"));el("hab-trial").listeners.change();
  assert.equal(el("hab-score").textContent,"66.00 / 100");
});

test("public archive sync merges new records and falls back on conflicting or failed data", async () => {
  const fs=require("node:fs"),vm=require("node:vm");
  const context=vm.createContext({AbortController,setTimeout,clearTimeout});
  vm.runInContext(fs.readFileSync(require.resolve("../site/archive-sync.js"),"utf8"),context);
  const trials=require("../site/records.json").model_trials;
  const merge=vm.runInContext("mergePublishedTrials",context), sync=vm.runInContext("syncPublishedTrials",context);
  assert.equal(trials.every(vm.runInContext("validModelTrial",context)),true);
  const bundled=trials.slice(1);
  const merged=merge(bundled,trials);
  assert.equal(merged[0].run_id,trials[0].run_id);
  assert.equal(merged.length,trials.length);
  const conflict={...bundled[0],content_sha256:"0".repeat(64)};
  assert.equal(merge(bundled,[conflict]),bundled);
  assert.equal(merge(bundled,[{run_id:"bad"}]),bundled);
  const offline=await sync(bundled,async()=>{throw Error("offline")});
  assert.equal(offline.trials,bundled);
  assert.equal(offline.synced,false);
  const online=await sync(bundled,async(url,opts)=>{
    assert.equal(opts.credentials,"omit"); assert.equal(opts.referrerPolicy,"no-referrer");
    assert.ok(!url.includes("api_key"));
    return {ok:true,json:async()=>({model_trials:trials})};
  });
  assert.equal(online.synced,true);
  assert.equal(online.trials.length,trials.length);
});
