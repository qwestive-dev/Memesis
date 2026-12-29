# Mimbo: direct LLM pilot

**Actual language-model evaluations; subjective, not human ratings.**

Four rounds authored and judged by the same ChatGPT model in one development conversation. No human voting. This was assistant-orchestrated, not an autonomous API run or independently blinded evaluation. Weighted totals are calculated from the recorded model scores.

| Round | Winning caption | Weighted judgment |
|---:|---|---:|
| 1 | Mimbo installed a mindfulness app. It now has 17 unread reminders to be present. | 8.325/10 |
| 2 | Mimbo turned on Do Not Disturb. His mindfulness app sent an emergency notification: be calm. | 8.635/10 |
| 3 | Mimbo missed one meditation session. URGENT: YOU ARE NOT RELAXING FAST ENOUGH. | 8.805/10 |
| 4 | Mimbo finally achieved inner peace. Your 7-day free trial has ended. | 9.115/10 |

[Full candidates, ratings, justifications and ancestry](assessments.json).

Recheck arithmetic and ancestry:

```sh
python -m memesis.mimbo.pilot examples/mimbo/pilot/assessments.json
```

This verifies the arithmetic and record integrity, not the objective correctness of humor judgments. Scores across rounds are not a calibrated trend.
