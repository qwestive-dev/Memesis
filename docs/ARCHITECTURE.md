# Architecture

Memesis has no frontend or database. State is an atomic JSON checkpoint.

```mermaid
flowchart LR
    CLI --> Engine
    Engine --> Generator
    Engine --> BlindJudge
    Engine --> Selection
    Generator --> Adapter
    BlindJudge --> Adapter
    Adapter --> DemoFixtures
    Adapter --> ModelEndpoint
    Selection --> JSONCheckpoint
    JSONCheckpoint --> Reports
```

| File | Responsibility |
|---|---|
| types.py | Domain objects and weighted evaluation |
| backend.py | Adapter interface and validated candidates |
| prompts.py | Distinct creator/judge instructions |
| demo.py | Deterministic offline fixtures, synthetic results |
| model.py | Opt-in HTTP model adapter |
| evolution.py | Population construction and generation loop |
| selection.py | Blind randomized IDs and ranking |
| state.py | Configuration, persistence and recovery |
| report.py | Terminal and Markdown outputs |
| audit.py | Consistency checks |
| metrics.py | Population and champion metrics |
| graph.py | Mermaid lineage output |
| csv_export.py | Tabular export |

## Persistence

Each complete generation is saved with an atomic replace. A failed generation does not overwrite the last complete checkpoint. Do not run several processes with the same state file simultaneously.
