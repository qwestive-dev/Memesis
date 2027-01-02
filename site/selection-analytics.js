"use strict";

// Analyze one recorded trial at a time. Do not double-count replayed ancestry
// across resumed runs, or repeated score observations as new candidates.
function summarizeSelection(trial) {
  if (!trial || trial.status !== "complete" || trial.verification !== "replay verified" ||
      !Array.isArray(trial.rounds) || !trial.rounds.length ||
      !/^\d+$/.test(String(trial.run_id)) || !/^\d+$/.test(String(trial.attempt))) return null;
  const origins = ["fresh","mutation","crossover"];
  const groups = Object.fromEntries(origins.map(k=>[k,{origin:k,births:0,eligible:0,seenAgain:0,scores:[],deltas:[]}]));
  const all = new Map(), generations=[];
  const lastGeneration = trial.rounds.length;
  for (let i=0;i<trial.rounds.length;i++) {
    const round=trial.rounds[i];
    if (!round || round.number!==i+1 || !Array.isArray(round.candidates) || !round.candidates.length) return null;
    const ids=new Set();
    for (const c of round.candidates) {
      if(!c || typeof c.id!=="string" || ids.has(c.id) || !Number.isFinite(c.score) ||
        c.score<0 || c.score>100 || !Array.isArray(c.parents)) return null;
      ids.add(c.id);
      if(all.has(c.id)) continue;
      const bucket = Object.hasOwn(groups,c.origin)?groups[c.origin]:null;
      const entry = {first:round.number,last:round.number,score:c.score,group:bucket,seenAgain:false};
      if(bucket){
        bucket.births++;bucket.scores.push(c.score);
        if(round.number<lastGeneration)bucket.eligible++;
        // Previous parent ratings must predate birth. Do not treat missing
        // parents or a same-generation reference as a zero-score parent.
        if(c.origin!=="fresh" && c.parents.length){
          const parents=[...new Set(c.parents)].map(id=>all.get(id));
          if(parents.every(p=>p && p.last<round.number)){
            bucket.deltas.push(c.score-Math.max(...parents.map(p=>p.score)));
          }
        }
      }
      all.set(c.id,entry);
    }
    const winner=round.candidates.find(c=>c.id===round.champion);
    if(!winner)return null;
    // Update all last observations after evaluating births against earlier scores.
    for(const c of round.candidates){
      const record=all.get(c.id);
      if(record.first<round.number && !record.seenAgain){
        record.seenAgain=true;
        if(record.group)record.group.seenAgain++;
      }
      record.last=round.number;record.score=c.score;
    }
    const scores=round.candidates.map(c=>c.score);
    generations.push({number:round.number,count:scores.length,min:Math.min(...scores),max:Math.max(...scores),
      mean:scores.reduce((a,b)=>a+b,0)/scores.length,champion:winner.score});
  }
  const median = values => {
    if(!values.length)return null;
    const v=[...values].sort((a,b)=>a-b),middle=Math.floor(v.length/2);
    return v.length%2?v[middle]:(v[middle-1]+v[middle])/2;
  };
  return {generations,groups:origins.map(k=>{
    const {scores,deltas,...g}=groups[k];
    return {...g,median:median(scores),best:scores.length?Math.max(...scores):null,
      parentComparisons:deltas.length,beatParents:deltas.filter(v=>v>0).length,medianDelta:median(deltas)};
  }),recordedCandidates:all.size,totalEvaluations:generations.reduce((a,g)=>a+g.count,0)};
}
if(typeof module!=="undefined" && module.exports) module.exports={summarizeSelection};

if(typeof document!=="undefined") (() => {
  if(!document.getElementById("selection-lab"))return;
  const get=id=>document.getElementById("sl-"+id);
  const el=(tag,label,cls)=>{const n=document.createElement(tag);if(label!==undefined)n.textContent=label;if(cls)n.className=cls;return n;};
  const fmt=n=>n===null?"—":n.toFixed(1);
  const delta=n=>n===null?"—":(n>0?"+":"")+n.toFixed(1);
  const labels={fresh:"New idea",mutation:"Mutation",crossover:"Crossover"};
  const selector=get("trial");
  const key=t=>t.run_id+"-"+t.attempt;
  let available=[],lastFeed="";
  function render(){
    const t=available.find(t=>key(t)===selector.value)||available[0],s=summarizeSelection(t);
    get("content").hidden=!s;
    if(!s){get("status").textContent="No completed verified trials available.";return;}
    get("status").textContent="Recorded trial "+t.run_id+" · "+t.judge;
    get("births").textContent=s.groups.reduce((sum,g)=>sum+g.births,0);
    get("evaluations").textContent=s.totalEvaluations;
    get("rounds").textContent=s.generations.length;
    get("source").href="https://github.com/qwestive-dev/Memesis/blob/main/examples/live/run-"+key(t)+".json";
    get("groups").replaceChildren(...s.groups.map((g,i)=>{
      const card=el("article",undefined,"sl-strategy");card.dataset.origin=g.origin;
      const h=el("div",undefined,"sl-strategy-head");h.append(el("h3",labels[g.origin]),el("span",g.births+" births"));
      const metrics=el("div",undefined,"sl-strategy-metrics");
      for(const [label,value] of [["Median birth score",fmt(g.median)],["Best birth score",fmt(g.best)],["Seen again",g.eligible?g.seenAgain+"/"+g.eligible:"—"]]){
        const m=el("div");m.append(el("small",label),el("strong",value));metrics.append(m);
      }
      const bar=el("progress");bar.max=100;bar.value=g.median??0;bar.setAttribute("aria-label",labels[g.origin]+" median birth rating");
      if(g.median===null)bar.hidden=true;
      const parent=el("p",g.parentComparisons?g.beatParents+"/"+g.parentComparisons+" scored above all recorded parents · median Δ "+delta(g.medianDelta):"No comparable parent scores.","sl-parent");
      card.append(h,metrics,bar,parent);return card;
    }));
    const rows=s.generations.map(g=>{
      const row=el("div",undefined,"sl-gen");
      const track=el("div",undefined,"sl-track");
      const range=el("span",undefined,"sl-range");range.style.left=g.min+"%";range.style.width=(g.max-g.min)+"%";
      const mean=el("span",undefined,"sl-mean");mean.style.left=g.mean+"%";mean.title="Mean "+fmt(g.mean);
      const champ=el("span",undefined,"sl-champion");champ.style.left=g.champion+"%";champ.title="Selected "+fmt(g.champion);
      track.setAttribute("aria-hidden","true");track.append(range,mean,champ);
      row.append(el("strong","G"+String(g.number).padStart(2,"0")),track,el("span",fmt(g.min)+"–"+fmt(g.max),"sl-number"),el("span",fmt(g.mean),"sl-number"),el("span",fmt(g.champion),"sl-number sl-selected"));return row;
    });
    get("chart").replaceChildren(...rows);
  }
  selector.addEventListener("change",render);
  window.renderSelectionAnalytics = incoming => {
    const next=(Array.isArray(incoming)?incoming:[]).filter(t=>summarizeSelection(t)&&Number.isFinite(Date.parse(t.finished_at))).sort((a,b)=>Date.parse(b.finished_at)-Date.parse(a.finished_at));
    const fingerprint=next.map(t=>key(t)+":"+t.content_sha256).join("|");
    if(fingerprint===lastFeed&&available.length)return;
    lastFeed=fingerprint;const previous=selector.value;available=next;
    selector.replaceChildren(...available.map(t=>{const o=el("option",t.finished_at.slice(0,10)+" · "+t.rounds.length+" gen · "+t.run_id);o.value=key(t);return o;}));
    if(available.some(t=>key(t)===previous))selector.value=previous;
    selector.disabled=!available.length;render();
  };
})();
