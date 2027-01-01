# Mimbo interaction lab

This is a **disabled-by-default, draft-only** foundation, not an operating automated
reply bot. It does not change autonomous X publishing. No X publishing endpoint is
called by these modules; X's written AI-reply approval is still required.

## Run development checks

1. GitHub Actions → Mimbo interaction lab → Run workflow on main.
2. Select tests-only (offline, zero API calls), then optionally hosted-pilot.
3. Pick humor, memory or computing. The hosted pilot uses exactly two model requests
   (creator with three candidates, then a separate judge); the verified lineage
   supplies the personality and evolutionary memory. No live posts are supplied.
4. Inspect the Actions summary and synthetic-interaction-report artifact.
   Hand-authored inputs and subjective model scores are development checks, not measured human feedback.

## Read-only mentions collector (not deployed)

The collector supports a 120-second interval, bounded reads, pagination, numeric
post IDs, conservative solicitation checks, opt-outs and a private SQLite queue.
It verifies the token belongs to @mimboai. The first run starts at current UTC time,
not historical mentions. A page-limit failure leaves the cursor unchanged.
The default estimated resource ceiling is 500 reads per rolling day; this is
not a billing cap, and identity requests, other endpoints and pricing can differ.

Run only after the operator has verified permitted access and costs. Supply
a separate short-lived user-context token securely through the local environment;
do not copy the existing rotating publisher secret or place credentials in
source control. Set MIMBO_MENTIONS_READ_ENABLED=true explicitly, then use
`python -m scripts.x_mentions --watch`. Token expiry and API failures stop the
collector; automatic token refresh and hosting are deliberately not implemented
in this release. Use a single instance with durable private storage. Do not use
the repository public Actions logs/artifacts for real interactions.

The private queue stores only post/author IDs, cursor and status, no inbound
post bodies. IDs are still X data: maintain access, deletion and opt-out handling
before operating a persistent service. Do not publish the database. Offline
review state enforces 5 draft reservations per rolling 10 minutes, 100 per rolling
24 hours, including uncertain attempts; rate caps are not a quota to fill.
The live detection queue is deliberately separated from the isolated development lab.
Real post processing with a third-party model requires approved use,
data retention/deletion handling and safe, consented review.

## Before production

- Obtain prior written approval from X for automatic AI replies and confirm the
  permitted data processing/retention use case.
- Establish coordinated OAuth refresh (existing publisher rotates a GitHub secret;
  running two independent consumers of that refresh token could invalidate it).
- Add persistent private hosting, a provider spending cap, per-resource billing
  accounting, actual interaction review UI, retention/deletion sync and monitoring.
- Add approval-gated reply publishing with one reply per opted-in interaction,
  verified reply target and handling of ambiguous API responses.
- Only then consider enabling automatic replies. Keep the X publisher separate.

No live scheduler, paid pilot, archive changes or X posts are enabled by this change.
