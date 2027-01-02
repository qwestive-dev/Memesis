const test=require("node:test"),assert=require("node:assert/strict");
const {buildLineageAtlas,atlasAncestors,atlasTraitChanges}=require("../site/lineage-atlas.js");
const c=(id,score,parents=[],genes={persona:"curious"},origin="fresh")=>({id,score,parents,genes,origin,ascii:"robot"});
const t=(rounds,extra={})=>({run_id:"42",attempt:"1",status:"complete",verification:"replay verified",rounds:rounds.map((candidates,i)=>({number:i+1,candidates})),...extra});
test("one node per recorded candidate, repeated scores retained",()=>{
 const g=buildLineageAtlas(t([[c("a",60),c("b",62)],[c("a",80),c("child",77,["a","b"],{persona:"sleepy"},"crossover")]]));
 assert.equal(g.nodes.size,3);assert.equal(g.columns[1].length,1);
 assert.deepEqual(g.nodes.get("a").observations.map(o=>o.score),[60,80]);
 assert.deepEqual(g.edges,[{from:"a",to:"child"},{from:"b",to:"child"}]);
 assert.deepEqual([...atlasAncestors(g,"child")].sort(),["a","b","child"]);
 assert.deepEqual(atlasTraitChanges(g,"child"),[{field:"persona",before:["curious"],after:"sleepy"}]);
});
test("unresolved and non-earlier parents are never fabricated as links",()=>{
 const g=buildLineageAtlas(t([[c("a",65,["unknown","later"])],[c("later",70,["a"])]]));
 assert.deepEqual(g.nodes.get("a").missing,["unknown","later"]);assert.equal(g.edges.length,1);
});
test("only complete verified trials and well-formed rounds",()=>{
 assert.equal(buildLineageAtlas(t([[c("a",50)]],{status:"incomplete"})),null);
 assert.equal(buildLineageAtlas(t([[c("a",50)]],{verification:"unknown"})),null);
 assert.equal(buildLineageAtlas(t([[c("a",50),c("a",55)]])),null);
});
test("actual bundled archive yields lineage, independent of other trials",()=>{
 const records=require("../site/records.json");
 const completed=records.model_trials.filter(t=>t.status==="complete");
 assert.ok(completed.length);
 for (const trial of completed){
   const g=buildLineageAtlas(trial);assert.ok(g.nodes.size);assert.equal(g.columns.length,trial.rounds.length);
   assert.equal([...g.nodes.values()].reduce((a,n)=>a+n.observations.length,0),trial.rounds.reduce((a,r)=>a+r.candidates.length,0));
   for(const e of g.edges)assert.ok(g.nodes.get(e.from).generation<g.nodes.get(e.to).generation);
 }
});
