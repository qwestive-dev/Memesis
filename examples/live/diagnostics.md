# Model trial diagnostics

Computed from the saved, replay-verified external model responses. No additional API calls.
Caption identity uses normalized setup and punchline text, not semantic similarity or visual identity.
Punchline identity ignores punctuation, case and whitespace. Recycled births reuse a punchline from an earlier round, even with a different setup.
Identical text can receive different scores because ASCII appearance can vary.
Changes in a retained candidate's score reflect a new judging context, not a mutation.
Resumed ledgers include earlier rounds; totals across separate ledgers must not be added as independent observations.
Only reported token counts are shown; missing usage is unknown, not zero-cost.

## Run 52644148009-1

Seed 99; 2 verified rounds; 0 inherited rounds.

| Role | Model | Usage coverage | Prompt tokens | Completion tokens |
| --- | --- | ---: | ---: | ---: |
| creator | `openai/gpt-oss-20b` | 2/2 | 3800 | 655 |
| judge | `openai/gpt-oss-120b` | 2/2 | 2642 | 1292 |

| Gen | Unique text / population | New distinct text | Parent copies / inherited births | Retained mean abs. score change | Duplicate score spread | Champion score | Origin |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 6/6 | 6 | 0/0 | — | — | 64.0 | founder |
| 2 | 6/6 | 4 | 1/4 | 10.0 | — | 66.0 | mutation |

| Gen | Unique punchlines / population | New distinct punchlines | Recycled punchline births / all births |
| ---: | ---: | ---: | ---: |
| 1 | 6/6 | 6 | 0/6 |
| 2 | 6/6 | 4 | 1/5 |

[Recorded trial ledger](run-52644148009-1.json) · [Actions run](https://github.com/qwestive-dev/Memesis/actions/runs/52644148009)

## Run 52667472897-1

Seed 100; 2 verified rounds; 0 inherited rounds.

| Role | Model | Usage coverage | Prompt tokens | Completion tokens |
| --- | --- | ---: | ---: | ---: |
| creator | `openai/gpt-oss-20b` | 2/2 | 3851 | 657 |
| judge | `openai/gpt-oss-120b` | 2/2 | 2643 | 1159 |

| Gen | Unique text / population | New distinct text | Parent copies / inherited births | Retained mean abs. score change | Duplicate score spread | Champion score | Origin |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 6/6 | 6 | 0/0 | — | — | 69.0 | fresh |
| 2 | 2/6 | 0 | 4/4 | 18.5 | 0.0 | 66.5 | fresh |

| Gen | Unique punchlines / population | New distinct punchlines | Recycled punchline births / all births |
| ---: | ---: | ---: | ---: |
| 1 | 6/6 | 6 | 0/6 |
| 2 | 2/6 | 0 | 5/5 |

[Recorded trial ledger](run-52667472897-1.json) · [Actions run](https://github.com/qwestive-dev/Memesis/actions/runs/52667472897)

## Run 52757724776-1

Seed 100; 5 verified rounds; 2 inherited rounds.

| Role | Model | Usage coverage | Prompt tokens | Completion tokens |
| --- | --- | ---: | ---: | ---: |
| creator | `openai/gpt-oss-20b` | 5/5 | 10410 | 1676 |
| judge | `openai/gpt-oss-120b` | 5/5 | 6640 | 2962 |

| Gen | Unique text / population | New distinct text | Parent copies / inherited births | Retained mean abs. score change | Duplicate score spread | Champion score | Origin |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 6/6 | 6 | 0/0 | — | — | 69.0 | fresh |
| 2 | 2/6 | 0 | 4/4 | 18.5 | 0.0 | 66.5 | fresh |
| 3 | 5/6 | 3 | 2/2 | 14.0 | 0.0 | 65.0 | fresh |
| 4 | 5/6 | 4 | 1/4 | 5.0 | 0.0 | 60.0 | fresh |
| 5 | 6/6 | 5 | 0/4 | 9.5 | — | 60.0 | mutation |

| Gen | Unique punchlines / population | New distinct punchlines | Recycled punchline births / all births |
| ---: | ---: | ---: | ---: |
| 1 | 6/6 | 6 | 0/6 |
| 2 | 2/6 | 0 | 5/5 |
| 3 | 5/6 | 3 | 2/5 |
| 4 | 5/6 | 4 | 1/5 |
| 5 | 6/6 | 5 | 0/5 |

[Recorded trial ledger](run-52757724776-1.json) · [Actions run](https://github.com/qwestive-dev/Memesis/actions/runs/52757724776)

## Run 52770158106-1

Seed 100; 7 verified rounds; 5 inherited rounds.

| Role | Model | Usage coverage | Prompt tokens | Completion tokens |
| --- | --- | ---: | ---: | ---: |
| creator | `openai/gpt-oss-20b` | 7/7 | 15874 | 2670 |
| judge | `openai/gpt-oss-120b` | 7/7 | 9309 | 4131 |

| Gen | Unique text / population | New distinct text | Parent copies / inherited births | Retained mean abs. score change | Duplicate score spread | Champion score | Origin |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 6/6 | 6 | 0/0 | — | — | 69.0 | fresh |
| 2 | 2/6 | 0 | 4/4 | 18.5 | 0.0 | 66.5 | fresh |
| 3 | 5/6 | 3 | 2/2 | 14.0 | 0.0 | 65.0 | fresh |
| 4 | 5/6 | 4 | 1/4 | 5.0 | 0.0 | 60.0 | fresh |
| 5 | 6/6 | 5 | 0/4 | 9.5 | — | 60.0 | mutation |
| 6 | 6/6 | 5 | 0/4 | 2.0 | — | 70.0 | crossover |
| 7 | 6/6 | 5 | 0/4 | 7.5 | — | 62.5 | crossover |

| Gen | Unique punchlines / population | New distinct punchlines | Recycled punchline births / all births |
| ---: | ---: | ---: | ---: |
| 1 | 6/6 | 6 | 0/6 |
| 2 | 2/6 | 0 | 5/5 |
| 3 | 5/6 | 3 | 2/5 |
| 4 | 5/6 | 4 | 1/5 |
| 5 | 6/6 | 5 | 0/5 |
| 6 | 6/6 | 5 | 0/5 |
| 7 | 6/6 | 5 | 0/5 |

[Recorded trial ledger](run-52770158106-1.json) · [Actions run](https://github.com/qwestive-dev/Memesis/actions/runs/52770158106)

## Run 52864087685-1

Seed 100; 9 verified rounds; 7 inherited rounds.

| Role | Model | Usage coverage | Prompt tokens | Completion tokens |
| --- | --- | ---: | ---: | ---: |
| creator | `openai/gpt-oss-20b` | 9/9 | 21546 | 3312 |
| judge | `openai/gpt-oss-120b` | 9/9 | 11954 | 5299 |

| Gen | Unique text / population | New distinct text | Parent copies / inherited births | Retained mean abs. score change | Duplicate score spread | Champion score | Origin |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 6/6 | 6 | 0/0 | — | — | 69.0 | fresh |
| 2 | 2/6 | 0 | 4/4 | 18.5 | 0.0 | 66.5 | fresh |
| 3 | 5/6 | 3 | 2/2 | 14.0 | 0.0 | 65.0 | fresh |
| 4 | 5/6 | 4 | 1/4 | 5.0 | 0.0 | 60.0 | fresh |
| 5 | 6/6 | 5 | 0/4 | 9.5 | — | 60.0 | mutation |
| 6 | 6/6 | 5 | 0/4 | 2.0 | — | 70.0 | crossover |
| 7 | 6/6 | 5 | 0/4 | 7.5 | — | 62.5 | crossover |
| 8 | 6/6 | 5 | 0/4 | 7.0 | — | 69.5 | crossover |
| 9 | 5/6 | 3 | 2/2 | 17.5 | 0.0 | 57.5 | fresh |

| Gen | Unique punchlines / population | New distinct punchlines | Recycled punchline births / all births |
| ---: | ---: | ---: | ---: |
| 1 | 6/6 | 6 | 0/6 |
| 2 | 2/6 | 0 | 5/5 |
| 3 | 5/6 | 3 | 2/5 |
| 4 | 5/6 | 4 | 1/5 |
| 5 | 6/6 | 5 | 0/5 |
| 6 | 6/6 | 5 | 0/5 |
| 7 | 6/6 | 5 | 0/5 |
| 8 | 6/6 | 5 | 0/5 |
| 9 | 5/6 | 3 | 2/5 |

[Recorded trial ledger](run-52864087685-1.json) · [Actions run](https://github.com/qwestive-dev/Memesis/actions/runs/52864087685)

## Run 52917246007-1

Seed 100; 11 verified rounds; 9 inherited rounds.

| Role | Model | Usage coverage | Prompt tokens | Completion tokens |
| --- | --- | ---: | ---: | ---: |
| creator | `openai/gpt-oss-20b` | 11/11 | 27334 | 4044 |
| judge | `openai/gpt-oss-120b` | 11/11 | 14605 | 6460 |

| Gen | Unique text / population | New distinct text | Parent copies / inherited births | Retained mean abs. score change | Duplicate score spread | Champion score | Origin |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 6/6 | 6 | 0/0 | — | — | 69.0 | fresh |
| 2 | 2/6 | 0 | 4/4 | 18.5 | 0.0 | 66.5 | fresh |
| 3 | 5/6 | 3 | 2/2 | 14.0 | 0.0 | 65.0 | fresh |
| 4 | 5/6 | 4 | 1/4 | 5.0 | 0.0 | 60.0 | fresh |
| 5 | 6/6 | 5 | 0/4 | 9.5 | — | 60.0 | mutation |
| 6 | 6/6 | 5 | 0/4 | 2.0 | — | 70.0 | crossover |
| 7 | 6/6 | 5 | 0/4 | 7.5 | — | 62.5 | crossover |
| 8 | 6/6 | 5 | 0/4 | 7.0 | — | 69.5 | crossover |
| 9 | 5/6 | 3 | 2/2 | 17.5 | 0.0 | 57.5 | fresh |
| 10 | 2/6 | 0 | 4/4 | 14.0 | 0.0 | 65.0 | fresh |
| 11 | 6/6 | 5 | 0/2 | 3.0 | — | 70.0 | fresh |

| Gen | Unique punchlines / population | New distinct punchlines | Recycled punchline births / all births |
| ---: | ---: | ---: | ---: |
| 1 | 6/6 | 6 | 0/6 |
| 2 | 2/6 | 0 | 5/5 |
| 3 | 5/6 | 3 | 2/5 |
| 4 | 5/6 | 4 | 1/5 |
| 5 | 6/6 | 5 | 0/5 |
| 6 | 6/6 | 5 | 0/5 |
| 7 | 6/6 | 5 | 0/5 |
| 8 | 6/6 | 5 | 0/5 |
| 9 | 5/6 | 3 | 2/5 |
| 10 | 2/6 | 0 | 5/5 |
| 11 | 6/6 | 5 | 0/5 |

[Recorded trial ledger](run-52917246007-1.json) · [Actions run](https://github.com/qwestive-dev/Memesis/actions/runs/52917246007)
