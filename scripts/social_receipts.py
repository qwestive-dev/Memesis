"""Export recorded standalone X publication receipts without network or model calls."""
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Invalid receipt timestamp")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Receipt timestamp must include a timezone")
    return stamp.astimezone(timezone.utc)


def _usage(value):
    # An absent or partial provider usage response is not zero compute.
    keys = ("requests", "responses_with_usage", "prompt_tokens", "completion_tokens")
    if not isinstance(value, dict) or any(type(value.get(k)) is not int or value[k] < 0 for k in keys):
        return None
    if not 0 < value["responses_with_usage"] <= value["requests"]:
        return None
    return {k: value[k] for k in keys}


def public_receipts(rows, limit=10):
    """Select accepted standalone posts, deduplicate IDs, and expose observed usage."""
    if not isinstance(rows, list) or not 1 <= limit <= 100:
        raise ValueError("Expected a receipt list and limit from 1 to 100")
    by_id = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("status") != "published":
            continue
        post_id = row.get("post_id")
        if not isinstance(post_id, str) or not re.fullmatch(r"[1-9][0-9]{0,18}", post_id):
            continue
        try:
            stamp = _timestamp(row.get("at"))
        except (TypeError, ValueError, OverflowError):
            continue
        item = {
            "post_id": post_id,
            "recorded_at": stamp.isoformat(),
            "url": "https://x.com/mimboai/status/" + post_id,
            "text": row.get("text") if isinstance(row.get("text"), str) else None,
            "generator": row.get("model") if isinstance(row.get("model"), str) else None,
            "reviewer": row.get("review_model") if isinstance(row.get("review_model"), str) else None,
            "generation_usage": _usage(row.get("usage")),
            "review_usage": _usage(row.get("review_usage")),
        }
        if post_id not in by_id or stamp > by_id[post_id][0]:
            by_id[post_id] = (stamp, item)
    return [item for _, item in sorted(by_id.values(), key=lambda pair: pair[0], reverse=True)[:limit]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=Path("social/publisher.json"))
    parser.add_argument("--limit", type=int, choices=range(1, 101), metavar="1-100", default=10)
    args = parser.parse_args()
    records = public_receipts(json.loads(args.ledger.read_text(encoding="utf-8")), args.limit)
    print(json.dumps({
        "scope": "recorded standalone posts accepted by X; not a live availability check or a billing report",
        "receipts": records,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
