# Personality development

Mimbo already has five possible heritable persona labels: curious, deadpan,
anxious, overconfident and sleepy. Protocol 1 makes their selection history
part of the next generation's creation context.

For each label the profile records the number of distinct births, number
of rounds won, and mean judge rating on first observation. It also records
the latest champion's persona, its current streak, and the last five champion
personas. A tie has no dominant persona. Retained champions count toward
survival but are not counted as new births.

The first seven generations of the published live lineage already show an
anxious champion in generations 3–7. This is an observation of the previous
protocol, not a result of giving the creator the new profile. Ratings are
subjective model evaluations and do not isolate the effect of persona.

When enabled, the creator receives a deterministic profile built from prior
rounds. The prompt encourages expressing inherited traits through actual
jokes and exploring underrepresented styles in fresh slots. These are
instructions to the model, not a guaranteed mutation rule. The judge still
sees only the rendered memes without historical hints or hidden persona labels.

The run ledger records the activation generation and the profile of each
subsequent round. Older rounds are unchanged, and offline replay rebuilds
both the prompt and profile. No additional model calls are required.

## Character account

Export a verified trial as a character card:

```sh
python -m scripts.character_card examples/live/run-52770158106-1.json
```

This outputs JSON containing the current persona, observed selection history,
a suggested writing voice, latest champion and draft-only account rules.
A separate writing model can use this as context for social post drafts.
The rules are guidance, not a security boundary. Review drafts before posting.
There is no X API integration, automatic posting, or private credential in
this feature. Persona statistics describe a search algorithm, not a mind.

The profile's influence on new live generations remains to be tested.
