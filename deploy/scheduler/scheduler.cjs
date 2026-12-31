// One-shot Railway cron dispatcher. No X or model credentials.
"use strict";
const REPO = "qwestive-dev/Memesis";
const BASE = "https://api.github.com/repos/" + REPO;
const WORKFLOW = "/actions/workflows/x-autopublish.yml";
function eligibility(ledger,runs,stamp,dailyLimit=48,lifetimeLimit=500){
 if(!Array.isArray(ledger)||!Array.isArray(runs)||!Number.isInteger(dailyLimit)||dailyLimit<1||dailyLimit>104||!Number.isInteger(lifetimeLimit)||lifetimeLimit<1)throw Error("Invalid scheduler configuration");
 if(ledger.some(r=>r.status!=="published"||typeof r.post_id!=="string"||! /^\d{10,25}$/.test(r.post_id)||!Number.isFinite(Date.parse(r.at))||Date.parse(r.at)>stamp))return "unresolved or invalid ledger";
 if(ledger.length>=lifetimeLimit)return "estimated lifetime post cap reached";
 if(runs.some(r=>r.status!=="completed"))return "publisher already running";
 const recent=ledger.filter(r=>stamp-Date.parse(r.at)<86400000);
 if(recent.length>=dailyLimit)return "daily post cap reached";
 const local=t=>Object.fromEntries(new Intl.DateTimeFormat("en-CA",{timeZone:"America/New_York",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",hourCycle:"h23"}).formatToParts(t).filter(x=>x.type!=="literal").map(x=>[x.type,x.value]));
 const current=local(stamp),quiet=Number(current.hour)>=21||Number(current.hour)<5;
 if(recent.length){const last=Math.max(...recent.map(r=>Date.parse(r.at))),prev=local(last),prevQuiet=Number(prev.hour)>=21||Number(prev.hour)<5;
  if(stamp-last<(quiet&&prevQuiet?55:8)*60000)return "posting interval not elapsed";
  if(quiet&&recent.some(r=>{const p=local(Date.parse(r.at));return ["year","month","day","hour"].every(k=>p[k]===current[k]);}))return "quiet-hour slot already used";
 }
 if(runs.some(r=>Number.isFinite(Date.parse(r.created_at))&&stamp-Date.parse(r.created_at)<8*60000))return "recent workflow dispatch";
 return "eligible";
}
async function run() {
  const mode = process.env.MIMBO_SCHEDULER_MODE || "disabled";
  if (mode === "disabled") { console.log("Scheduler disabled. No API calls or posts."); return; }
  if (!["check","publish"].includes(mode)) throw Error("Invalid scheduler mode");
  const token = process.env.MIMBO_SCHEDULER_TOKEN;
  if (!token) throw Error("Scheduler token missing");
  const daily = Number(process.env.MIMBO_SCHEDULER_DAILY_LIMIT || "48");
  const lifetime = Number(process.env.MIMBO_SCHEDULER_LIFETIME_LIMIT || "500");
  const headers = {Authorization: "Bearer " + token, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"};
  async function request(path, options = {}) {
    const r = await fetch(BASE + path, { ...options, headers: {...headers, ...options.headers}, redirect:"error", signal:AbortSignal.timeout(15000) });
    if (!r.ok) throw Error("GitHub API status " + r.status);
    return r;
  }
  const ledger = await (await request("/contents/social/publisher.json?ref=main",{headers:{Accept:"application/vnd.github.raw+json"}})).json();
  const jobs = await (await request(WORKFLOW + "/runs?per_page=20")).json();
  const workflow = await (await request(WORKFLOW)).json();
  if (workflow.state !== "active") { console.log("Publisher workflow not active"); return; }
  const result = eligibility(ledger,jobs.workflow_runs,Date.now(),daily,lifetime);
  console.log("Scheduler check:", result, "| mode:", mode);
  if (mode !== "publish" || result !== "eligible") return;
  // Never retry an ambiguous dispatch. Next cron execution re-checks GitHub.
  const response = await request(WORKFLOW + "/dispatches",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ref:"main",inputs:{mode:"publish"}})});
  console.log("Dispatch accepted by GitHub:", response.status, "(not a publication receipt)");
}
module.exports={eligibility};
if(require.main===module) run().catch(e=>{ console.error("Scheduler stopped:", e.message);process.exitCode=1;});
