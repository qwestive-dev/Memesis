"use strict";

// Candidate IDs are scoped to a trial. Repeated evaluations are observations,
// not new births; resumed trials are inspected separately, never summed.
function buildLineageAtlas(trial) {
  if (!trial || trial.status !== "complete" || trial.verification !== "replay verified" ||
      !/^\d+$/.test(String(trial.run_id)) || !/^\d+$/.test(String(trial.attempt)) ||
      !Array.isArray(trial.rounds)) return null;
  const nodes = new Map();
  const columns = [];
  for (const round of trial.rounds) {
    if (round.number !== columns.length + 1 || !Array.isArray(round.candidates)) return null;
    const column = [];
    const seen = new Set();
    for (const c of round.candidates) {
      if (!c || typeof c.id !== "string" || seen.has(c.id) ||
          !Number.isFinite(c.score) || c.score < 0 || c.score > 100 ||
          !c.genes || !Array.isArray(c.parents) || typeof c.ascii !== "string") return null;
      seen.add(c.id);
      let n = nodes.get(c.id);
      if (!n) {
        n = {id:c.id, generation:round.number, candidate:c, observations:[], parents:[], missing:[]};
        nodes.set(c.id,n); column.push(n);
      }
      n.observations.push({generation:round.number,score:c.score,reason:c.reason,components:c.components});
    }
    columns.push(column);
  }
  const edges = [];
  for (const n of nodes.values()) {
    for (const id of new Set(n.candidate.parents)) {
      const parent = nodes.get(id);
      if (!parent || parent.generation >= n.generation) { n.missing.push(id); continue; }
      n.parents.push(id); edges.push({from:id,to:n.id});
    }
  }
  return {nodes,columns,edges};
}
function atlasAncestors(graph,id) {
  const found = new Set();
  const todo = [id];
  while (todo.length) {
    const next = todo.pop();
    if (found.has(next) || !graph.nodes.has(next)) continue;
    found.add(next);
    todo.push(...graph.nodes.get(next).parents);
  }
  return found;
}
function atlasTraitChanges(graph,id) {
  const n = graph.nodes.get(id);
  if (!n) return [];
  const parents = n.parents.map(p => graph.nodes.get(p).candidate.genes);
  if (!parents.length) return [];
  return ["eyes","mouth","pose","persona","setup","punchline"].flatMap(field => {
    const before = [...new Set(parents.map(g => g[field] ?? "—"))];
    const after = n.candidate.genes[field] ?? "—";
    return before.includes(after) ? [] : [{field,before,after}];
  });
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {buildLineageAtlas,atlasAncestors,atlasTraitChanges};
}

if (typeof document !== "undefined") (() => {
  const root = document.getElementById("lineage-atlas");
  if (!root) return;
  const get = id => document.getElementById("la-"+id);
  const el = (tag,text,cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const trialSelect = get("trial");
  const viewport = get("viewport"), board = get("board"), grid = get("grid"), canvas = get("edges");
  let trials = [], graph = null, trial = null, selected = "", feedKey = "", buttons = new Map();
  const score = v => Number(v).toFixed(1).replace(/\.0$/,"");
  const type = c => c.origin === "fresh" ? "new" : c.origin || "unknown";
  const trialKey = t => t.run_id+"-"+t.attempt;
  function drawEdges() {
    if (!graph || !board.offsetWidth) return;
    const w = board.offsetWidth, h = board.offsetHeight;
    const ratio = Math.min(2,window.devicePixelRatio || 1,16384/Math.max(w,h));
    canvas.width = Math.ceil(w*ratio); canvas.height = Math.ceil(h*ratio);
    canvas.style.width = w+"px";canvas.style.height = h+"px";
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.scale(ratio,ratio);
    const bounds = board.getBoundingClientRect(), path = atlasAncestors(graph,selected);
    for (const edge of graph.edges) {
      const a = buttons.get(edge.from)?.getBoundingClientRect(), b = buttons.get(edge.to)?.getBoundingClientRect();
      if (!a || !b) continue;
      const x1=a.right-bounds.left,y1=(a.top+a.bottom)/2-bounds.top;
      const x2=b.left-bounds.left,y2=(b.top+b.bottom)/2-bounds.top;
      const active=path.has(edge.from)&&path.has(edge.to);
      ctx.strokeStyle=active?"#b5fd80":"#31553b";ctx.lineWidth=active?2:1;
      ctx.beginPath();ctx.moveTo(x1,y1);
      const bend=Math.max(12,(x2-x1)*.42);
      ctx.bezierCurveTo(x1+bend,y1,x2-bend,y2,x2,y2);ctx.stroke();
    }
  }
  function select(id,scroll=false) {
    const n = graph?.nodes.get(id);
    if (!n) return;
    selected = id;
    const c=n.candidate, lineage=atlasAncestors(graph,id);
    for(const [key,button] of buttons) {
      button.setAttribute("aria-pressed",String(key===id));
      button.classList.toggle("la-ancestor",lineage.has(key));
    }
    get("candidate").textContent=id;
    get("ascii").textContent=c.ascii;
    get("setup").textContent=c.genes.setup;
    get("punch").textContent=c.genes.punchline;
    get("detail-meta").textContent="First recorded in G"+n.generation+" · "+type(c)+" · "+(c.genes.persona||"unrecorded persona");
    const obs=n.observations;
    get("ratings").replaceChildren(...obs.map(o=>{
      const row=el("div",undefined,"la-rating"),p=el("progress");
      p.max=100;p.value=o.score;p.setAttribute("aria-label","Generation "+o.generation+" score");
      row.append(el("span","G"+o.generation),p,el("strong",score(o.score)));return row;
    }));
    get("reason").textContent=obs[obs.length-1].reason||"No recorded explanation.";
    const parentButtons=n.parents.map(p=>{
      const b=el("button",p,"la-parent");b.type="button";b.addEventListener("click",()=>select(p,true));return b;
    });
    get("parents").replaceChildren(...parentButtons);
    get("parent-note").textContent=n.missing.length ? "Unresolved parent references: "+n.missing.join(", ") :
      n.parents.length ? "Select a parent to follow its recorded ancestry." : "No earlier parents recorded.";
    const changes=atlasTraitChanges(graph,id);
    get("changes").replaceChildren(...changes.map(v=>{
      const row=el("div",undefined,"la-change");
      row.append(el("span",v.field),el("small",v.before.join(" / ")),el("strong",v.after));return row;
    }));
    get("change-note").textContent=changes.length ? "Traits not present in any recorded parent." : "No new trait values relative to available parents.";
    if (!n.parents.length) get("change-note").textContent="No recorded parents for comparison.";
    if(scroll) {
      const b=buttons.get(id);
      if(b) viewport.scrollTo({left:b.offsetLeft-24,behavior:window.matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"});
    }
    drawEdges();
  }
  function render() {
    trial = trials.find(t=>trialKey(t)===trialSelect.value)||trials[0];
    graph=buildLineageAtlas(trial);
    if(!graph || !graph.nodes.size){get("content").hidden=true;get("status").textContent="No completed, replay-verified lineage available.";return;}
    get("content").hidden=false;
    get("status").textContent="Recorded model trial · "+trial.run_id;
    get("births").textContent=graph.nodes.size;
    get("observations").textContent=[...graph.nodes.values()].reduce((sum,n)=>sum+n.observations.length,0);
    get("edges-count").textContent=graph.edges.length;
    get("generations").textContent=graph.columns.length;
    get("source").href="https://github.com/qwestive-dev/Memesis/blob/main/examples/live/run-"+trialKey(trial)+".json";
    buttons=new Map();
    grid.replaceChildren(...graph.columns.map((col,i)=>{
      const column=el("div",undefined,"la-column");
      column.append(el("h3","G"+String(i+1).padStart(2,"0")));
      for(const n of col){
        const b=el("button",undefined,"la-node");b.type="button";b.dataset.origin=type(n.candidate);
        b.append(el("span",n.id,"la-id"),el("strong",n.candidate.genes.persona||"Unrecorded"),el("span",type(n.candidate)+" · "+score(n.observations[0].score)+"/100","la-node-meta"));
        b.addEventListener("click",()=>select(n.id));buttons.set(n.id,b);column.append(b);
      }
      if(!col.length)column.append(el("p","No new candidates","la-empty"));
      return column;
    }));
    const champion=trial.rounds.at(-1).champion;
    select(graph.nodes.has(selected)?selected:graph.nodes.has(champion)?champion:graph.nodes.keys().next().value);
    const active=buttons.get(selected);
    if(active && (active.offsetLeft<viewport.scrollLeft || active.offsetLeft+active.offsetWidth>viewport.scrollLeft+viewport.clientWidth)) {
      viewport.scrollLeft=Math.max(0,active.offsetLeft-24);
    }
    requestAnimationFrame(drawEdges);
  }
  trialSelect.addEventListener("change",()=>{selected="";viewport.scrollLeft=0;render();});
  if(typeof ResizeObserver!=="undefined") new ResizeObserver(drawEdges).observe(grid);
  else window.addEventListener("resize",drawEdges);
  window.renderLineageAtlas = incoming => {
    const next=(Array.isArray(incoming)?incoming:[]).filter(t=>buildLineageAtlas(t)?.nodes.size)
      .sort((a,b)=>Date.parse(b.finished_at)-Date.parse(a.finished_at));
    const key=next.map(t=>trialKey(t)+":"+t.content_sha256).join("|");
    if(key===feedKey && trials.length) return;
    feedKey=key;const current=trialSelect.value;trials=next;
    trialSelect.replaceChildren(...trials.map(t=>{
      const o=el("option",t.finished_at.slice(0,10)+" · "+t.rounds.length+" gen · "+t.run_id);o.value=trialKey(t);return o;
    }));
    trialSelect.disabled=!trials.length;
    if(trials.some(t=>trialKey(t)===current))trialSelect.value=current;
    get("status").textContent=trials.length?"Recorded model trial":"No completed, replay-verified lineage available.";
    render();
  };
})();
