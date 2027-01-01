# Mimbo automatic interaction worker

The existing Memesis publishing cron and its credentials are unchanged. The isolated
`mimbo-interactions` service continues its existing mode by default. There is no public
HTTP server and no need for Railway CLI or SSH.

## Configuration

Use the existing Railway service and persistent volume mounted at `/data`, with
`RAILWAY_DOCKERFILE_PATH=/deploy/interactions-review/Dockerfile`. Retain
`MIMBO_MENTIONS_APP_BEARER`, `MIMBO_MENTIONS_DAILY_READ_LIMIT` (20–500), and the
dedicated `MIMBO_REPLY_OPENROUTER_KEY` for OpenRouter (or `MIMBO_REPLY_MODEL_KEY` for the legacy Groq path). Use one replica only. Do not add credentials to GitHub.

Modes for `MIMBO_INTERACTIONS_MODE`:

- `watch`: existing read-only detection every two minutes.
- `auto-draft`: automatically refetch fresh solicited mentions, identify a supported
  intent locally, and generate a reviewed draft. Does not authorize or post anything.
- `auto-reply`: automatic public replies, only once platform eligibility is confirmed.
  Requires `MIMBO_REPLY_POLICY_CONFIRMED=true` and `MIMBO_REPLY_PUBLISH_ENABLED=true`.
  Do not set the policy flag on the basis of another account's activity. X's
  [Automation Rules](https://help.x.com/en/rules-and-policies/x-automation) currently
  explicitly require approval for AI-powered automatic replies. Confirm with X
  that this use case is eligible before activation.

The live mode uses a separate confidential OAuth 2.0 app and a refresh token issued
for @mimboai with scopes tweet.read, tweet.write, users.read, offline.access.
Set these three private Railway variables from that app (never send credentials
through chat):
- `MIMBO_REPLY_CLIENT_ID`
- `MIMBO_REPLY_CLIENT_SECRET`
- `MIMBO_REPLY_REFRESH_TOKEN`

The worker exchanges the refresh token for user access, confirms the account's
identity before each publication, and persists rotated credentials in a separate
0600 SQLite file on the volume. Do not reuse the scheduler's refresh token.
If refresh outcome is ambiguous, reauthorize and supply a fresh refresh token.
The app-only bearer can read mentions but cannot publish. Verify available X API
credits and LLM-provider usage independently.

## Limits and behavior

- Live mode accepts direct conversations addressed to Mimbo: questions, greetings,
  feedback, and direct replies. Incidental mentions, sensitive inputs, financial/crypto
  references, other mentions, links, and posts over five minutes old are skipped.
  Age is checked from the actual X creation timestamp before generation and posting.
- A locally defined non-identifying topic description is sent to the configured model provider, never the
  actual X text or account IDs. Unfamiliar subjects receive a conversational
  clarification rather than an answer invented from unseen details.
- Creator produces three alternatives. In live mode the numeric quality score
  does not block publication; safety approval and deterministic validation remain
  mandatory. Private draft threshold remains 75/100. No claim of sentience,
  financial promotions or links.
- Live mode polls every 60 seconds, with at most four publication attempts per rolling five minutes and a 45-second per-author cooldown. The five-minute freshness limit and configured daily X read budget remain. The private draft lab retains its separate draft limit.
- A fresh opt-out poll and target lookup precede the write. Repeated text and
  repeat target IDs are blocked; an uncertain send stops further automatic publication.
  The December 31 migration performs a single bounded, read-only timeline reconciliation
  of a pre-existing expired uncertain receipt; a non-confirmed target is permanently retired
  without claiming success or retrying it. Later ambiguous writes still stop publication.
- Auto-draft receipts remain private and are not automatically sent after switching modes.
- The logs contain counts, decisions, confirmed public reply receipt IDs and fixed thread-context labels, not inbound text, tokens or outgoing drafts.
  `MIMBO_AUTO_CYCLE` with decision `draft-ready` confirms model generation;
  `published` is logged only after a successful X receipt.
- To stop model generation and public replies, return to `watch` and redeploy.
  To stop all API activity, set `disabled` and redeploy.

Do not promote the draft-only mode as real public publishing. The automated test
workflow uses fake transports and models, and does not call external APIs.

## Interaction intelligence V3: social memory

Live replies now use up to three locally recognized conversation topics, conversational
intent (why/how/what, preference, joke, question, greeting, feedback, request or casual)
and explicit feedback categories. This avoids treating a message about both cats and
humor as only a humor question. Exact text, account IDs and other identifying data
are never sent to the reply model. Genuinely unknown subjects can receive clarification; direct reactions use bounded reaction labels instead.

After a confirmed public reply, the existing persistent private volume increments
daily topic, intent and feedback counters. These are aggregate categorical counts,
not audience profiles or a text corpus. Counts are retained for 30 days; two or
more explicit feedback examples in a category can introduce a style suggestion
(e.g. shorter replies, more varied phrasing or less forced humor). Up to five
screened, previously confirmed Mimbo-generated replies from the last seven days
are passed as examples of phrasing to avoid repeating. Nothing from an inbound
post is retained as raw text, and no additional model or X API calls are made.
The existing quality-independent safety check, spending limits, one-reply rule,
opt-outs, five-minute freshness and uncertain-send protection are unchanged.
This is inference-time context retrieval and rule-based adaptation, not model
fine-tuning or training on X data. Counters reflect confirmed interactions since the memory feature was activated; earlier interactions are not replayed. The logs show MIMBO_SOCIAL_MEMORY_UPDATED after
a successful aggregate update, without logging user content.

## Interaction intelligence V4: threaded conversation

See [the latest technical update](interaction-intelligence-v4.md) for the exact-parent retrieval path, reaction classifier, candidate ranking changes, OpenRouter migration, and verified live evidence.
