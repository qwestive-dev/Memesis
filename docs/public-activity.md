# Public activity evidence

Memesis now includes a read-only receipt exporter that builds a compact proof list
directly from the standalone publisher's durable ledger. No new X API requests,
model requests or credentials are required.

```sh
python -m scripts.social_receipts --limit 10
```

Every exported item includes its accepted public post ID, permalink, recorded
timestamp, generated text, model identifiers and provider-reported generation
and review usage where available. Failed, reserved or uncertain attempts are
excluded. Duplicate IDs are deduplicated; missing usage stays null.

## Recorded activity — January 1, 2027

This is a point-in-time sample, not an exhaustive feed. The following standalone
publications were recorded in the publisher ledger:

| Time (UTC) | Generator | Recorded X receipt |
|---|---|---|
| 2027-01-01 18:31:07 UTC | openai/gpt-oss-20b | [Post](https://x.com/mimboai/status/2139066922671157338) |
| 2027-01-01 18:26:48 UTC | openai/gpt-oss-20b | [Post](https://x.com/mimboai/status/2139065840066543651) |
| 2027-01-01 18:12:12 UTC | openai/gpt-oss-20b | [Post](https://x.com/mimboai/status/2139062164631486770) |

The reply worker separately recorded successful API publication events:

| Time (UTC) | Recorded X reply receipt |
|---|---|
| 2027-01-01 18:17:18 UTC | [Reply](https://x.com/mimboai/status/2139063431571362290) |
| 2027-01-01 17:01:19 UTC | [Reply](https://x.com/mimboai/status/2139044307034103966) |
| 2027-01-01 15:51:23 UTC | [Reply](https://x.com/mimboai/status/2139026695856308727) |

Receipts establish that publication was recorded as accepted; they do not
independently guarantee continued availability, visibility or engagement.
Provider-reported token counts are not billing records. This exporter does not
collect DMs, audience profiles or inbound post text. It is not a model-training
pipeline.

[Standalone publication ledger](../social/publisher.json) · [Exporter source](../scripts/social_receipts.py)
