const test=require("node:test"),assert=require("node:assert/strict"),{eligibility}=require("./scheduler.cjs");
const day=Date.parse("2026-12-31T01:47:00Z"),night=Date.parse("2026-12-31T03:25:00Z");
const row=t=>({at:new Date(t).toISOString(),status:"published",post_id:"2138446993122873711"});
test("day cooldown",()=>{assert.equal(eligibility([row(day-20*60000)],[],day),"eligible");assert.equal(eligibility([row(day-3*60000)],[],day),"posting interval not elapsed")});
test("quiet hour",()=>{assert.equal(eligibility([row(night-20*60000)],[],night),"posting interval not elapsed");assert.equal(eligibility([row(night-61*60000)],[],night),"eligible")});
test("fail closed and caps",()=>{assert.equal(eligibility([{...row(day-600000),status:"reserved"}],[],day),"unresolved or invalid ledger");assert.equal(eligibility([],[{status:"queued"}],day),"publisher already running");assert.equal(eligibility([row(day-600000)],[],day,1),"daily post cap reached")});
