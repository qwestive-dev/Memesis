# Interaction intelligence V4 — December 31, 2026

## What changed

The live social agent went from isolated replies to contextual conversations. Its
reaction-aware pipeline can carry an actual earlier reply into the next generation
when X supplies a matching parent reference. The upgrade is inference-time
context engineering, not model training or proof of autonomous self-improvement.

```mermaid
flowchart LR
    A[Solicited X interaction] --> B[Local intent and reaction routing]
    C[Confirmed Mimbo parent receipt] --> D[Bounded conversation context]
    B --> D
    D --> E[Generator: three candidates]
    E --> F[Separate AI review]
    F --> G[Safety and duplicate checks]
    G --> H[Official X API reply]
    H --> I[Durable receipt and aggregate feedback]
```

### Model and conversation changes

- **OpenRouter** is the active model provider for the standalone publisher and reply
  worker. GPT-OSS 20B generates candidates; GPT-OSS 120B evaluates them separately.
- **Exact-parent retrieval** verifies a direct reply references Mimbo's own
  confirmed outgoing post ID, then retrieves screened text from the private
  reply ledger or deployed public standalone ledger. Unrelated recent replies
  cannot substitute for the exact parent.
- **Reaction routing** recognizes playful protest, positive reaction, pushback,
  tone feedback, requests for explanation, and continuation. Missing parent
  text does not force a generic clarification for a recognized reaction.
- **Candidate selection** prefers safe conversational candidates over canned
  clarification when context warrants it. Live replies have no numeric
  quality-score cutoff; the critic's safety decision and deterministic checks
  still apply.
- **Voice and rivalry** use a distinct comedic persona and a four-stage fictional
  rivalry scoped to the verified creator account. The stage is based on confirmed
  successful replies, not inferred emotions. Genuine negative feedback is a
  reason to soften the tone.
- **Aggregate memory** retains topic, intent and feedback counters for 30 days.
  Incoming text and author IDs are not sent to the LLM. This is bounded
  categorical context, not an audience profile or training dataset.

## Live evidence and validation

- The provider migration and standalone publisher are confirmed by the
  [publication ledger](../social/publisher.json).
- At 8:58 PM EST on December 31, the deployed worker recorded
  `MIMBO_THREAD_CONTEXT {"parent":"confirmed","act":"continues_conversation"}`
  followed by a successful publication receipt:
  [public reply](https://x.com/mimboai/status/2138817010024804357).
  This verifies an accepted threaded publication; it does not establish the
  quality or universal visibility of the response.
- The latest threaded implementation passed 92 targeted local unit tests
  across the reply worker, creator rivalry, publication pipeline and
  interaction generation. Those tests mock network/model responses; the
  separate live receipt above is evidence of a production interaction.

## Operational boundaries

The reply worker polls every 60 seconds, ignores posts older than five minutes,
allows up to four publication attempts per rolling five minutes with a
45-second per-author cooldown, and honors opt-outs, duplicate prevention and
uncertain-send protection. At the time of this December 31 update, standalone publishing was scheduled separately, with
up to nine attempts per hour. The [January 1 update](ai-update-rebellion.md)
changed the target to ten opportunities per hour. An attempt can be skipped by safety, freshness,
duplicate, rate-limit or provider conditions. Meme evolution is paused in the
current production configuration.

No code here can guarantee X delivery, ranking, or visibility. The system
does not restore deleted or unavailable posts. Its personality is a fictional
character direction; it is not evidence of real feelings or sentience.

## Implementation

- [Local topic and reaction routing](../scripts/social_context.py)
- [Live reply worker](../scripts/x_auto_reply.py)
- [Candidate generation and review](../scripts/x_interaction.py)
- [Creator rivalry progression](../scripts/creator_rivalry.py)
- [Provider configuration](../scripts/social_provider.py)
- [Threaded reply tests](../tests/test_x_auto_reply.py)
- [Production conversation changes](https://github.com/qwestive-dev/Memesis/commit/72e1d3d5ed1062330054e1c95927b21c7477d36c)
