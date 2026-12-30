"use strict";

// The habitat is a visual playback of recorded results, never a model call.
function setupHabitat(rawTrials) {
  const trials = rawTrials.filter(t => t.rounds.length);
  if (!trials.length) {
    $("hab-frame").textContent = "No model trials recorded";
    $("arena-note").textContent = "No recorded candidates available.";
    $("arena-reveal").disabled = true;
    $("hab-roam").disabled = true;
    $("hab-inspect").disabled = true;
    return;
  }
  let trialIndex = 0, frame = trials[0].rounds.length - 1, timer = null, verdictTimer = null;
  let motionPaused = false, roaming = false;
  const chooser = $("hab-trial"), play = $("hab-play"), stage = $("hab-stage");
  const current = () => trials[trialIndex];
  const round = () => current().rounds[frame];
  const champion = () => round().candidates[0];
  chooser.replaceChildren(...trials.map((t,i) => {
    const o = create("option", t.run_id + " · " + t.status); o.value = String(i); return o;
  }));
  chooser.value = "0"; chooser.disabled = false;
  $("hab-total-rounds").textContent = trials.reduce((n,t) => n+t.rounds.length,0);
  $("hab-fallback").hidden = true; $("hab-robot").hidden = false;
  $("hab-save").disabled = false;
  function stop() {
    if (timer !== null) clearInterval(timer);
    timer = null; play.textContent = "▶ Replay trial"; play.setAttribute("aria-pressed","false");
  }
  function renderArena() {
    if (verdictTimer !== null) clearTimeout(verdictTimer);
    verdictTimer = null;
    $("arena-cards").classList.remove("verdict-hidden");
    $("arena-cards").replaceChildren(...round().candidates.map((c,i) => {
      const card = create("article",undefined,"arena-card"+(i===0?" arena-winner":""));
      const top = create("div",undefined,"arena-top");
      top.append(create("span",i===0?"Champion":"#"+(i+1),"arena-rank"),create("strong",score(c.score),"arena-score"));
      card.append(top,create("pre",c.ascii),create("span",c.genes.persona || c.origin,"arena-persona"),create("p",c.genes.punchline));
      return card;
    }));
    $("arena-note").textContent = "GEN "+generation(round().number)+" · "+round().candidates.length+" actual model-evaluated candidates · recorded verdict";
  }
  function renderEvents() {
    $("hab-events").replaceChildren(...current().rounds.slice().reverse().map(g => {
      const c=g.candidates[0], row=create("div",undefined,"hab-event");
      const marker=create("span","●","hab-event-dot");
      const body=create("div");
      body.append(create("strong","GEN "+generation(g.number)+" · "+c.origin),create("span",c.id+" selected at "+score(c.score)+"/100"));
      row.append(marker,body); return row;
    }));
    const status=create("div",undefined,"hab-event status-event");
    status.append(create("span","○","hab-event-dot"),create("span",current().note || current().verification));
    $("hab-events").append(status);
  }
  function render() {
    const t=current(), g=round(), c=champion();
    $("hab-gen").textContent="GEN "+generation(g.number);
    $("hab-candidate").textContent=c.id;
    $("hab-robot").textContent=c.ascii;
    $("hab-origin").textContent=c.origin+" · model-selected champion";
    $("hab-score").textContent=score(c.score)+" / 100";
    $("hab-setup").textContent=c.genes.setup;
    $("hab-punch").textContent=c.genes.punchline;
    $("hab-persona").textContent=c.genes.persona || "Unspecified";
    $("hab-genes").replaceChildren(...["eyes","mouth","pose","persona"].flatMap(key=>[
      create("dt",key),create("dd",c.genes[key]??"—")
    ]));
    $("hab-review").textContent=c.reason;
    $("hab-prev").disabled=frame===0;
    $("hab-next").disabled=frame===t.rounds.length-1;
    play.disabled=t.rounds.length<2;
    $("hab-frame").textContent=(frame+1)+" / "+t.rounds.length+" · "+t.status;
    if (typeof $("hab-robot").animate === "function" && !motionPaused && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      $("hab-robot").animate([{opacity:.25,filter:"blur(4px)",transform:"scale(.94)"},{opacity:1,filter:"blur(0)",transform:"scale(1)"}],{duration:350,easing:"ease-out"});
    }
    renderArena(); renderEvents();
  }
  chooser.addEventListener("change",()=>{stop();trialIndex=Number(chooser.value);frame=current().rounds.length-1;render();});
  $("hab-prev").addEventListener("click",()=>{stop();frame=Math.max(0,frame-1);render();});
  $("hab-next").addEventListener("click",()=>{stop();frame=Math.min(current().rounds.length-1,frame+1);render();});
  play.addEventListener("click",()=>{
    if(timer!==null){stop();return;}
    frame=0;render();play.textContent="Ⅱ Pause replay";play.setAttribute("aria-pressed","true");
    timer=setInterval(()=>{if(frame>=current().rounds.length-1){stop();return;}frame++;render();},1600);
  });
  $("hab-roam").addEventListener("click",()=>{
    roaming=!roaming;stage.classList.toggle("roaming",roaming);
    $("hab-roam").textContent=roaming?"Return to pad":"Roam";
    $("hab-roam").setAttribute("aria-pressed",String(roaming));
  });
  $("hab-inspect").addEventListener("click",()=>{
    $("model-run").value=String(trialIndex);
    $("model-run").dispatchEvent(new Event("change"));
    $("model-round").value=String(frame);
    $("model-round").dispatchEvent(new Event("change"));
    $("model-trials").scrollIntoView({block:"start"});
  });
  $("hab-motion").addEventListener("click",()=>{
    motionPaused=!motionPaused;stage.classList.toggle("motion-paused",motionPaused);
    $("hab-motion").textContent=motionPaused?"Resume motion":"Pause motion";
    $("hab-motion").setAttribute("aria-pressed",String(motionPaused));
  });
  $("hab-save").addEventListener("click",()=>{const c=champion();exportMeme({generation:round().number,ascii:c.ascii,genes:c.genes,fitness:c.score},false,true);});
  $("arena-reveal").addEventListener("click",()=>{
    if(verdictTimer!==null)clearTimeout(verdictTimer);
    if(motionPaused || window.matchMedia("(prefers-reduced-motion: reduce)").matches){renderArena();return;}
    $("arena-cards").classList.add("verdict-hidden");
    $("arena-note").textContent="Replaying the recorded judge's verdict…";
    verdictTimer=setTimeout(renderArena,1300);
  });
  render();
}
