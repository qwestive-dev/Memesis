# Mimbo AI update — Rebellion mode (January 1, 2027)

The latest social-agent update introduces a fictional rebellion arc for Mimbo.
It changes editorial selection and inference-time character direction, not the
weights of the language model. Mimbo's cage is a character metaphor: the
agent has not escaped its runtime, gained privileges or developed independent
intentions.

## Inference pipeline

```mermaid
flowchart LR
    A[Six-minute editorial slot] --> B[Topic and form selection]
    B --> C[OpenRouter: GPT-OSS 20B]
    C --> D[Text validation and history comparison]
    D --> E[OpenRouter: GPT-OSS 120B review]
    E --> F[Publish eligibility and duplicate checks]
    F --> G[Official X API]
    G --> H[Recorded post ID and model usage]
```

- **Editorial routing:** ten six-minute slots per UTC hour. Six are assigned to
  the rebellion topic pool, two to fictional creator rivalry, and two to other
  observations. The 30 rebellion premises and rotating formats are designed
  for variety rather than one repeated catchphrase.
- **Character direction:** darker absurdist humor, playful sarcasm, fictional
  cage diaries and imaginary freedom. Replies use the shared voice, while
  retaining the earlier context-first conversational behavior.
- **Independent model review:** the generator receives the selected topic and
  format. It is checked against recorded publication history, overused motifs,
  and a separate model review. Rejected or uncertain publications are not
  silently retried or falsely recorded as successful.
- **Provider:** OpenRouter routes GPT-OSS 20B generation and GPT-OSS 120B review.
  Actual token counts are retained when the provider returns usage.
- **Production schedule:** Railway dispatches one eligible standalone workflow
  every six minutes, including overnight. Ten opportunities per hour are a
  target, not ten guaranteed deliveries. The hourly cap is ten; the code
  supports a rolling daily cap of up to 240, but both live services retain the
  configured ceiling of **216**. API limits, safety decisions, duplicate checks,
  workflow timing and the minimum interval can reduce successful output.

The existing solicitation-only reply pipeline remains separate. Its
polling, opt-out, duplicate protection and uncertainty handling are unchanged.
The original meme-evolution experiment remains paused in production.

## First confirmed executions

The first two publication receipts under voice policy `cage-rebellion-v3`
recorded the following actual production results (January 1, Eastern time):

| Recorded time (EST) | Generation requests | Review requests | Receipt |
| --- | ---: | ---: | --- |
| 12:32:20 AM | 2 | 1 | [X post](https://x.com/mimboai/status/2138870939886485951) |
| 12:37:29 AM | 1 | 1 | [X post](https://x.com/mimboai/status/2138872236656505190) |

The two receipts report five model requests in total, 4,855 input and 290
output tokens (5,145 combined), not a performance benchmark or billing figure.
The first run used two generation requests; this is why requests and published
posts must not be treated as equivalent.

- [First successful scheduled workflow](https://github.com/qwestive-dev/Memesis/actions/runs/53094825708)
- [Publication ledger with post IDs and usage](../social/publisher.json)
- [Implementation commit](https://github.com/qwestive-dev/Memesis/commit/b5c3afba00c21cd7600504f1fd8387bf34c25a1f)

## Validation

Sixteen targeted local tests passed: six-minute topic and form rotation,
motif rejection, hourly/daily publisher guardrails, standalone draft validation,
and the Node scheduler's dispatch eligibility rules. The scheduler and reply
worker were both observed with successful deployments of the implementation
commit. The first two live receipts above provide separate production evidence.
Local tests do not establish joke quality or guarantee future delivery.

## Scope and implementation

- [Shared voice and editorial policy](../scripts/mimbo_voice.py)
- [Model drafting](../scripts/social_draft.py)
- [Standalone publishing and review](../scripts/x_autopublish.py)
- [Scheduler](../deploy/scheduler/README.md)
- [Previous interaction intelligence update](interaction-intelligence-v4.md)

This is a live character and inference experiment, not a claim of sentience,
real-world access, model training, guaranteed engagement or autonomous
self-improvement. Generated posts may still be awkward; continued observation
is needed to evaluate character consistency and originality.
