const {test}=require("node:test");
const assert=require("node:assert/strict");
const {parseMissionReceipts}=require("../site/mission.js");
const receipt={status:"published",post_id:"2138400441754931266",text:"A robot joke.",at:"2026-12-30T22:22:46Z",source:{generation:7,personality:"anxious"},usage:{completion_tokens:70}};
test("only published receipts are shown; untrusted text stays plain",()=>{
  const rows=parseMissionReceipts([{status:"attempting",text:"secret draft"},receipt]);
  assert.equal(rows.length,1);assert.equal(rows[0].text,"A robot joke.");assert.equal(rows[0].tokens,70);
});
test("invalid IDs, duplicate receipts and unrecognized persona fail closed",()=>{
  for(const input of [[{...receipt,post_id:"javascript:bad"}],[receipt,receipt],[{...receipt,source:{generation:7,personality:"unknown"}}]])assert.throws(()=>parseMissionReceipts(input));
});
test("receipts sorted newest first",()=>{
 const later={...receipt,at:"2026-12-30T22:52:46Z",post_id:"2138400441754931267"};
 assert.equal(parseMissionReceipts([receipt,later])[0].id,later.post_id);
});
