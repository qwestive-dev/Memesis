"use strict";

// The API key never leaves Actions. This reads only the public static archive.
const PUBLIC_ARCHIVE = "https://raw.githubusercontent.com/qwestive-dev/Memesis/main/site/records.json";

function validModelTrial(t) {
  return t && /^\d+$/.test(t.run_id) && /^\d+$/.test(t.attempt) &&
    typeof t.finished_at === "string" && Number.isFinite(Date.parse(t.finished_at)) &&
    ["complete", "incomplete"].includes(t.status) &&
    /^[a-f0-9]{64}$/.test(t.content_sha256) &&
    Array.isArray(t.rounds) && t.rounds.length > 0 && t.rounds.length <= 100 &&
    t.rounds.every((round, i) => round && round.number === i + 1 &&
      Array.isArray(round.candidates) && round.candidates.length >= 4 &&
      round.candidates.length <= 8 && round.champion === round.candidates[0]?.id &&
      round.candidates.every(c => c && typeof c.id === "string" &&
        typeof c.ascii === "string" && typeof c.reason === "string" &&
        Array.isArray(c.parents) && c.parents.every(p => typeof p === "string") &&
        c.genes && typeof c.genes.setup === "string" && typeof c.genes.punchline === "string" &&
        Number.isFinite(c.score) && c.score >= 0 && c.score <= 100 &&
        c.components && ["humor", "originality", "relatability", "shareability", "clarity"]
          .every(key => Number.isFinite(c.components[key]))));
}

function mergePublishedTrials(bundled, remote) {
  const key = t => t.run_id + "-" + t.attempt;
  if (!Array.isArray(remote) || remote.length > 500 || !remote.every(validModelTrial)) {
    return bundled;
  }
  const saved = new Map(bundled.map(t => [key(t), t]));
  for (const trial of remote) {
    if (saved.has(key(trial)) && saved.get(key(trial)).content_sha256 !== trial.content_sha256) {
      return bundled; // Do not silently replace a published receipt.
    }
    if (!saved.has(key(trial))) saved.set(key(trial), trial);
  }
  return [...saved.values()].sort((a, b) => Date.parse(b.finished_at) - Date.parse(a.finished_at));
}

async function syncPublishedTrials(bundled, fetcher = fetch) {
  const controller = new AbortController();
  const deadline = setTimeout(() => controller.abort(), 4000);
  try {
    const response = await fetcher(PUBLIC_ARCHIVE, {
      cache: "no-store", credentials: "omit", referrerPolicy: "no-referrer",
      signal: controller.signal
    });
    if (!response.ok) return {trials: bundled, synced: false};
    const payload = await response.json();
    const trials = mergePublishedTrials(bundled, payload.model_trials);
    return {trials, synced: trials !== bundled};
  } catch {
    return {trials: bundled, synced: false};
  } finally {
    clearTimeout(deadline);
  }
}
