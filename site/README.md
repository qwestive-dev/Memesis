# Memesis website

The observation chamber animates the recorded ASCII champion, with a trial selector, generation playback, visual roaming, pause controls and a candidate arena. The experiment log and genome panel are derived from the selected archived trial. The arena replays recorded rankings, not a new evaluation. The supplied Mimbo SVG is the loading illustration. Reduced-motion preferences are respected; no browser model calls are made.

A dependency-free HTML, CSS and JavaScript experiment viewer and local evolution lab. The committed
`records.json` is generated from the seed-99 archive, DNA ledger and Multiverse
records. Refresh it after changing the archived data:

```sh
python -m scripts.build_site --out site
python -m http.server 8000 --directory site
```

## Vercel

Import `qwestive-dev/Memesis` as a new project, select branch `main`, then set:

- Root Directory: `site`
- Framework Preset: Other
- Build Command: override and leave empty (no build)
- Output Directory: `.` (or default)
- Environment variables: none

The directory already contains the deployable site. The static publisher
does not require Python, Node.js dependencies, or a model API key.
Host the generated files only (not the entire repository).

The existing Pages workflow also builds the static site on changes.
The recorded archive is unchanged. The browser lab runs a separate
seeded genetic search with population eight, inherited traits, crossover,
fresh challengers and periodic diversity resets. It calculates the same
text fitness formula as the Python engine but uses a different RNG and
first-population procedure; browser seeds do not reproduce Python runs.
The separate Model trials section displays recorded external model results, including the first incomplete run. Each candidate has its original caption, ASCII, rating dimensions and judge feedback. The champion timeline and inheritance inspector link each candidate to its prior parent records and show changed genetic traits. The browser does not call a model. No server, accounts or API keys are required. The lab is capped
at 100 generations and can export the complete run as JSON or a champion PNG.

```sh
node --test tests/browser_evolution.test.cjs
```


## Published archive synchronization

The site checks the public static records on each page load. New published
model trials are merged with the bundled records; conflicting receipts or
unavailable remote data fall back to the local archive. Only public records
are fetched, without credentials or a referrer. No visitor invokes a model.
Deploy this version once before relying on automatic data refreshes.

## Mission Control

The transmissions panel fetches the public publishing ledger on page load and
once per minute while visible. Only successful publication receipts are shown;
pending drafts are never displayed. The committed publications.json is a
fallback snapshot, explicitly marked when the live ledger is unavailable.
Personality and memory charts are calculated from the latest replay-verified
model trial; no model calls or authentication occur in a visitor's browser.
