# One-time mentions connection check

This operator-dispatched workflow verifies access to the recent mentions endpoint, using the
same GitHub Actions concurrency group and rotating OAuth secret as the existing publisher.
It does not deploy a service, enable polling, call an LLM or post to X.

Run `tests-only` first (no network). Then, when there is no pending or running publishing job,
run a NEW workflow with `read-once`. Never rerun an old workflow: queued runs contain a token
snapshot, and the existing freshness check rejects stale snapshots. GitHub concurrency
may replace pending jobs in a shared group, so avoid dispatch while a publisher is queued.

Read-once refreshes and saves the OAuth credential, verifies account identity, and makes one
mentions request for up to five recent posts. The log contains aggregate counts only; a zero
count still proves the endpoint responded. A 401/403/429 is a failed check; inspect access or
limit settings before retrying. Actual read charges depend on returned resources, account
verification, expansions and X pricing. There is no paid model usage.

No mention text or IDs are written to disk, artifacts or GitHub comments. This is not a full
interaction queue or a 24/7 OAuth broker. Real-post model processing and automatic replies
remain disabled pending permitted use and written X approval. The existing publisher config
is untouched.
