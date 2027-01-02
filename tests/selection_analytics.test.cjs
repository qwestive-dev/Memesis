const test=require("node:test"),assert=require("node:assert/strict");
const {summarizeSelection}=require("../site/selection-analytics.js");
const c=(id,score,origin="fresh",parents=[])=>({id,score,origin,parents});
const t=(rounds,extra={})=>({run_id:"11",attempt:"1",status:"complete",verification:"replay verified",rounds:rounds.map((candidates,i)=>({number:i+1,candidates,champion:candidates[0].id})),...extra});
test("counts births once, excludes founder and final-generation births from survival opportunities",()=>{
 const s=summarizeSelection(t([[c("a",60),c("founder",50,"founder")],[c("b",70,"mutation",["a"]),c("a",65)],[c("d",90,"fresh"),c("b",69,"mutation",["a"])]]));
 assert.equal(s.recordedCandidates,4);assert.equal(s.totalEvaluations,6);
 assert.deepEqual(s.groups[0],{origin:"fresh",births:2,eligible:1,seenAgain:1,median:75,best:90,parentComparisons:0,beatParents:0,medianDelta:null});
 assert.equal(s.groups[1].births,1);assert.equal(s.groups[1].medianDelta,10);assert.equal(s.groups[1].seenAgain,1);
});
test("parent comparisons use most recent prior score, not a newer score in current generation",()=>{
 const s=summarizeSelection(t([[c("a",50),c("b",80)],[c("a",70),c("b",60)],[c("a",100),c("cross",75,"crossover",["a","b"])]]));
 const g=s.groups[2];assert.equal(g.parentComparisons,1);assert.equal(g.beatParents,1);assert.equal(g.medianDelta,5);
});
test("missing or same-round parent references are excluded and ties do not count as improvement",()=>{
 const s=summarizeSelection(t([[c("a",60)],[c("x",65,"mutation",["not-found"]),c("y",70,"mutation",["x"]),c("z",60,"mutation",["a"])]]));
 assert.equal(s.groups[1].parentComparisons,1);assert.equal(s.groups[1].beatParents,0);assert.equal(s.groups[1].medianDelta,0);
});
test("rejects incomplete trials, missing winners and duplicate candidate IDs",()=>{
 assert.equal(summarizeSelection(t([[c("a",60)]],{status:"incomplete"})),null);
 assert.equal(summarizeSelection(t([[c("a",60),c("a",63)]])),null);
 const x=t([[c("a",60)]]);x.rounds[0].champion="missing";assert.equal(summarizeSelection(x),null);
});
test("recorded archive preserves exact candidate and evaluation counts",()=>{
 const {model_trials}=require("../site/records.json");
 const completed=model_trials.filter(t=>t.status==="complete"&&t.verification==="replay verified");
 assert.ok(completed.length);
 for(const trial of completed){
   const s=summarizeSelection(trial);assert.ok(s);
   const rows=trial.rounds.flatMap(r=>r.candidates),ids=new Set(rows.map(c=>c.id));
   assert.equal(s.recordedCandidates,ids.size);assert.equal(s.totalEvaluations,rows.length);
   for(const g of s.groups){assert.ok(g.seenAgain<=g.eligible);assert.ok(g.beatParents<=g.parentComparisons);}
 }
});
