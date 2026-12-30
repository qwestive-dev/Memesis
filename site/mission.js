"use strict";

// Read-only public data. Do not execute remote text or expose pending drafts.
const missionLedger = "https://raw.githubusercontent.com/qwestive-dev/Memesis/main/social/publisher.json";
const missionRepo = "https://github.com/qwestive-dev/Memesis";
const missionVoices = {
  curious: "Literal questions and curious observations of ordinary human habits.",
  deadpan: "Short, understated observations; the punchline does the work.",
  anxious: "Overthinking harmless problems and self-deprecating humor.",
  overconfident: "Tiny victories treated as enormous accomplishments.",
  sleepy: "Low-energy absurdity and reluctant enthusiasm."
};
const missionNode = (id) => document.getElementById(id);
let missionPosts = [], missionVisible = 3, missionLoading = false;
function missionElement(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function missionLink(label, url) {
  const a = missionElement("a", label);
  a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer";
  return a;
}
function parseMissionReceipts(payload) {
  if (!Array.isArray(payload) || payload.length > 10000) throw new Error("Invalid ledger");
  const seen = new Set();
  return payload.filter(r => r && r.status === "published").map(r => {
    if (typeof r.post_id !== "string" || !/^\d{10,25}$/.test(r.post_id) ||
        typeof r.text !== "string" || !r.text.trim() || r.text.length > 280 ||
        !Number.isFinite(Date.parse(r.at)) || seen.has(r.post_id) ||
        !Number.isInteger(r.source?.generation) || r.source.generation < 1 ||
        !Object.hasOwn(missionVoices, r.source.personality)) throw new Error("Invalid receipt");
    seen.add(r.post_id);
    return {id:r.post_id, text:r.text, at:r.at, generation:r.source.generation, persona:r.source.personality,
      tokens:Number.isSafeInteger(r.usage?.completion_tokens) && r.usage.completion_tokens >= 0 ? r.usage.completion_tokens : null};
  }).sort((a,b) => Date.parse(b.at)-Date.parse(a.at));
}
function renderMissionFeed() {
  missionNode("mission-post-count").textContent = missionPosts.length.toLocaleString("en-US");
  const feed = missionNode("mission-feed");
  const formatter = new Intl.DateTimeFormat(undefined,{dateStyle:"medium",timeStyle:"short"});
  feed.replaceChildren(...missionPosts.slice(0,missionVisible).map(r => {
    const row=missionElement("article",undefined,"transmission-row");
    const avatar=missionElement("div","[=]","transmission-avatar"); avatar.setAttribute("aria-hidden","true");
    const content=missionElement("div");
    const meta=missionElement("div",undefined,"transmission-meta");
    const date=missionElement("time",formatter.format(new Date(r.at))); date.dateTime=r.at;
    meta.append(missionElement("strong","Mimbo"),missionElement("span","@mimboai"),date);
    const proof=missionElement("div",undefined,"transmission-proof");
    proof.append(missionElement("span","GEN "+String(r.generation).padStart(3,"0"),"receipt-chip"),
      missionElement("span",r.persona,"receipt-chip"));
    if(r.tokens!==null) proof.append(missionElement("span",r.tokens+" output tokens","receipt-chip"));
    proof.append(missionLink("View post ↗","https://x.com/mimboai/status/"+r.id));
    content.append(meta,missionElement("p",r.text,"transmission-text"),proof);
    row.append(avatar,content); return row;
  }));
  if(!missionPosts.length) feed.append(missionElement("p","No successful publication receipts in the loaded ledger.","mission-disclaimer"));
  missionNode("mission-more").hidden=missionPosts.length<=missionVisible;
}
async function fetchMissionReceipts(url) {
  const c=new AbortController(); const timeout=setTimeout(()=>c.abort(),5000);
  try{
    const response=await fetch(url,{cache:"no-store",credentials:"omit",referrerPolicy:"no-referrer",signal:c.signal});
    if(!response.ok) throw new Error("Ledger unavailable");
    return parseMissionReceipts(await response.json());
  }finally{clearTimeout(timeout)}
}
async function refreshMissionFeed() {
  if(missionLoading)return;
  missionLoading=true;
  missionNode("mission-refresh").disabled=true;
  missionNode("mission-feed-status").textContent="Checking public publication receipts…";
  try{
    missionPosts=await fetchMissionReceipts(missionLedger);
    renderMissionFeed();
    missionNode("mission-feed-status").textContent="Public ledger checked "+new Date().toLocaleTimeString([], {hour:"2-digit",minute:"2-digit"})+" · local time";
  }catch{
    try{
      if(!missionPosts.length) missionPosts=await fetchMissionReceipts("./publications.json");
      renderMissionFeed();
      missionNode("mission-feed-status").textContent="Public ledger unavailable · showing last available snapshot";
    }catch{
      missionNode("mission-feed-status").textContent="Publication receipts unavailable · try refresh";
    }
  }finally{missionLoading=false;missionNode("mission-refresh").disabled=false}
}
function setupMission(trials, synced) {
  missionNode("mission-sync").textContent = synced ? "Public archive checked" : "Bundled archive";
  const trial = trials.find(t=>t.verification==="replay verified" && t.rounds?.length);
  if(!trial) return;
  const rounds=trial.rounds;
  const champions=rounds.map(r=>r.candidates[0]);
  const persona=champions.at(-1).genes.persona;
  missionNode("mission-persona").textContent=persona||"Unspecified";
  missionNode("mission-voice").textContent=missionVoices[persona]||"No voice profile recorded.";
  missionNode("mission-round-label").textContent=rounds.length+" recorded rounds";
  const counts=Object.fromEntries(Object.keys(missionVoices).map(k=>[k,0]));
  for(const c of champions) if(Object.hasOwn(counts,c.genes.persona))counts[c.genes.persona]++;
  missionNode("mission-traits").replaceChildren(...Object.entries(counts).sort((a,b)=>b[1]-a[1]).map(([k,n])=>{
    const row=missionElement("div",undefined,"mission-trait"+(k===persona?" current":""));
    const track=missionElement("div",undefined,"trait-track");
    const fill=missionElement("i");fill.style.width=(n/rounds.length*100)+"%";track.append(fill);
    row.append(missionElement("span",k),track,missionElement("b",n+"/"+rounds.length));return row;
  }));
  const values=champions.map(c=>c.score);
  missionNode("mission-best").textContent=Math.max(...values).toFixed(1);
  missionNode("mission-low").textContent=Math.min(...values).toFixed(1);
  missionNode("mission-fitness").replaceChildren(...values.map((v,i)=>{
    const bar=missionElement("span");bar.style.height=Math.max(1,Math.min(100,v))+"%";
    bar.title="Generation "+rounds[i].number+": "+v+"/100";return bar;
  }));
  missionNode("mission-fitness").setAttribute("aria-label","Champion model ratings, 0 to 100: "+values.join(", "));
  missionNode("mission-memory-note").textContent="These are recorded model ratings in the latest replay-verified trial, including inherited rounds. They do not measure human laughter.";
}
if (typeof document !== "undefined") document.addEventListener("DOMContentLoaded",()=>{
  missionNode("mission-evidence").append(
    missionLink("Inspect publication receipts ↗",missionRepo+"/blob/main/social/publisher.json"),
    missionLink("View publishing runs ↗",missionRepo+"/actions/workflows/x-autopublish.yml"),
    missionLink("Explore source code ↗",missionRepo)
  );
  missionNode("mission-refresh").addEventListener("click",refreshMissionFeed);
  missionNode("mission-more").addEventListener("click",()=>{missionVisible+=6;renderMissionFeed()});
  refreshMissionFeed();
  setInterval(()=>{if(!document.hidden)refreshMissionFeed()},60000);
});
if(typeof module!=="undefined")module.exports={parseMissionReceipts};
