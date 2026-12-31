"""One-time read-only check of X mentions using the shared publisher OAuth lock."""
import json
import os
import re

from scripts.x_authorize import AuthorizationError
from scripts.x_cloud_check import (
    REPOSITORY, assert_fresh, parse_credentials, rotate_and_verify, save_secret,
)
from scripts.x_mentions import XReadClient, classify, identifier

SAMPLE_SIZE = 5


def check_recent(client, bot_id):
    """One mentions request, return counts only, never raw X content."""
    if not identifier(bot_id):
        raise ValueError("Invalid verified account ID")
    payload = client.get(f"/users/{bot_id}/mentions", {
        "max_results": SAMPLE_SIZE,
        "post.fields": "entities,created_at",
        "expansions": "author_id,in_reply_to_user_id",
    })
    if not isinstance(payload, dict) or payload.get("errors") or not isinstance(payload.get("meta"), dict):
        raise ValueError("Incomplete mentions response")
    posts = payload.get("data", [])
    if not isinstance(posts, list) or len(posts) > SAMPLE_SIZE:
        raise ValueError("Invalid mentions sample")
    count = payload["meta"].get("result_count")
    if type(count) is not int or count != len(posts):
        raise ValueError("Invalid sample count")
    counts = {"posts_read": len(posts), "review_candidates": 0, "opt_outs": 0, "ignored": 0}
    for row in posts:
        _, _, action = classify(row, bot_id)
        counts[{"queue":"review_candidates", "opt-out":"opt_outs", "ignore":"ignored"}[action]] += 1
    return counts


def main():
    if os.environ.get("MIMBO_MENTIONS_CHECK_ENABLED") != "true":
        raise AuthorizationError("Read-only check is disabled.")
    if (os.environ.get("GITHUB_REPOSITORY", "").casefold() != REPOSITORY.casefold()
        or os.environ.get("GITHUB_REF") != "refs/heads/main"
        or os.environ.get("GITHUB_RUN_ATTEMPT") != "1"):
        raise AuthorizationError("Run only a new workflow on main.")
    run = os.environ.get("GITHUB_RUN_ID", "")
    if not run.isdecimal():
        raise AuthorizationError("Invalid workflow run identifier.")
    credentials = parse_credentials(os.environ.get("MIMBO_X_OAUTH", ""))
    rotator = os.environ.get("MIMBO_SECRET_ROTATOR", "")
    if not rotator.startswith("github_pat_"):
        raise AuthorizationError("Scoped rotator required.")
    print("Checking OAuth freshness under shared workflow lock", flush=True)
    assert_fresh(run, os.environ.get("RUN_METADATA_TOKEN", ""), rotator)
    token = rotate_and_verify(credentials, lambda updated: save_secret(updated, rotator))
    print("Verified @mimboai; refreshed token saved. Reading at most five recent mentions.", flush=True)
    counts = check_recent(XReadClient(token), credentials["user_id"])
    print("MENTIONS_READ_OK " + json.dumps(counts), flush=True)
    print("No post bodies, account IDs or credentials saved. No model calls or X publications.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except AuthorizationError as exc:
        # All built-in OAuth errors are already sanitized; do not print arbitrary response fields.
        message = str(exc)
        safe = {
            "Read-only check is disabled.", "Run only a new workflow on main.",
            "Invalid workflow run identifier.", "Scoped rotator required.",
            "OAuth secret changed at or after queue time. Start a fresh workflow run.",
            "GitHub secret operation failed; check the scoped rotator token.",
        }
        match = re.match(r"^(Token refresh|Account verification): HTTP ([0-9]{3})", message)
        raise SystemExit((message if message in safe else
                          match.group(0) if match else "OAuth check failed safely.") + " No post attempted.") from None
    except (ValueError, RuntimeError, OSError, KeyError, TypeError, AttributeError) as exc:
        match = re.match(r"^X read HTTP ([0-9]{3});", str(exc))
        raise SystemExit((match.group(0) if match else type(exc).__name__) +
                         " Read check stopped safely. No post attempted.") from None
