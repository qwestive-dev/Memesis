# Contributing

The most useful work is better mutation operators, better judging, or better ways
of measuring diversity. Small changes are welcome.

## Before opening a PR

Run the tests from the repository root:

```sh
python -m unittest discover -s tests -v
```

If you change the character engine, also check the published run against the
regression test. Changes to the genetic algorithm may legitimately change the
trajectory; if so, describe the change and record the new run separately.

## Code conventions

Use descriptive names, keep functions focused, and prefer comments that explain
why a constraint exists. Keep provider-specific code out of the genetic search.
Don't add a runtime dependency unless it solves a real problem.

The README artwork is generated from the archived run. To rebuild it:

```sh
python scripts/render_readme_assets.py
```

For experiment contributions, include the seed, backend, model settings if
applicable, and score provenance. Test fixture scores, heuristic fitness and
direct model assessments must stay distinct. Do not commit credentials.
