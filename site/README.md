# Memesis website

A dependency-free HTML, CSS and JavaScript experiment viewer. The committed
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
This viewer displays recorded data instead of running a continuous online
evolution process.
