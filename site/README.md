# Memesis website

A small read-only experiment viewer, built from the original seed-99
archive and the three recorded Multiverse champions. It uses plain HTML,
CSS and JavaScript. No server-side application or credentials.

Preview locally from the repository root:

```sh
python -m scripts.build_site
python -m http.server 8000 --directory runs/site
```

Open http://localhost:8000. The builder validates the archive and DNA
identity ledger before assembling a single JSON payload.

GitHub Pages is configured through `.github/workflows/pages.yml`. Select
**GitHub Actions** as the publishing source in repository Settings → Pages.
The workflow rebuilds the static site when its source or archive changes.

This viewer shows recorded fitness and replay, not a continuous online
evolution process.
