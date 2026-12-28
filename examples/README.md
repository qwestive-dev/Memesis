# Example run

The `demo-20.json` run is a deterministic, offline **simulation**. Its captions are scripted fixtures and its scores are synthetic; there were no AI model calls or human votes.

Reproduce from a fresh state path:

```sh
python -m memesis run --backend demo --seed 42 --generations 20 --state runs/reproduce.json
python -m memesis audit --state runs/reproduce.json
```

The compact exports are generated from that exact checkpoint: lineage, champion Markdown, metrics, and CSV.
