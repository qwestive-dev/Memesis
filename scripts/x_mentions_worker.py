"""Railway read-only public mentions worker. Never uses publishing OAuth or an LLM."""
import json
import os
import time
from pathlib import Path
from scripts.interaction_memory import InteractionMemory
from scripts.x_mentions import XReadClient, classify, identifier, poll, POLL_SECONDS, USERNAME

DATA = Path("/data")
DB = DATA / "interactions.sqlite3"


def lookup_bot(client):
    data = client.get("/users/by/username/" + USERNAME).get("data", {})
    if data.get("username", "").casefold() != USERNAME or not identifier(data.get("id")):
        raise ValueError("Bot identity could not be verified")
    return data["id"]


def sample(client, memory, bot_id, limit):
    receipt = memory.reserve_read(5, limit)
    result = client.get(f"/users/{bot_id}/mentions", {
        "max_results": 5, "post.fields": "entities,created_at",
        "expansions": "author_id,in_reply_to_user_id",
    })
    data, meta = result.get("data", []), result.get("meta")
    if (not isinstance(data, list) or len(data) > 5 or not isinstance(meta, dict)
            or meta.get("result_count") != len(data)):
        raise ValueError("Invalid mentions sample")
    memory.reconcile_read(receipt, len(data))
    counts = {"read": len(data), "candidates": 0, "opt_outs": 0, "ignored": 0}
    for item in data:
        _, _, action = classify(item, bot_id)
        counts[{"queue": "candidates", "ignore": "ignored", "opt-out": "opt_outs"}[action]] += 1
    return counts


def run(mode, token, memory, limit, sleep=time.sleep):
    if mode not in ("check", "watch") or not token:
        raise ValueError("Read mode or app bearer missing")
    client = XReadClient(token)
    bot_id = memory.get("public_bot_id")
    if not identifier(bot_id):
        bot_id = lookup_bot(client)
        memory.set("public_bot_id", bot_id)
    if mode == "check":
        print("MENTIONS_SAMPLE " + json.dumps(sample(client, memory, bot_id, limit)), flush=True)
        return
    print("READ_ONLY_WATCH interval=120s daily_post_read_limit=" + str(limit), flush=True)
    while True:
        start = time.monotonic()
        try:
            print("MENTIONS_POLL " + json.dumps(poll(client, memory, bot_id, limit)), flush=True)
        except ValueError as exc:
            if str(exc) != "Estimated daily read limit reached":
                raise
            print("READ_LIMIT_PAUSE", flush=True)
            sleep(900)
            continue
        except RuntimeError as exc:
            if not str(exc).startswith(("X read HTTP 429;", "X read HTTP 5")):
                raise
            print("X_TEMPORARY_ERROR_PAUSE", flush=True)
            sleep(900)
            continue
        sleep(max(0, POLL_SECONDS - (time.monotonic() - start)))


def main():
    mode = os.getenv("MIMBO_INTERACTIONS_MODE", "disabled")
    if mode == "disabled":
        print("INTERACTION_WORKER_DISABLED; no API calls", flush=True)
        return
    if mode not in ("check", "watch"):
        raise ValueError("Unknown worker mode")
    limit = int(os.getenv("MIMBO_MENTIONS_DAILY_READ_LIMIT", "500"))
    if not 20 <= limit <= 500:
        raise ValueError("Daily read limit must be 20-500")
    # Docker image deliberately does not create /data. Refuse ephemeral storage.
    if os.getenv("RAILWAY_VOLUME_MOUNT_PATH") != str(DATA) or not DATA.is_dir():
        raise ValueError("Attach the Railway volume at /data")
    token = os.getenv("MIMBO_MENTIONS_APP_BEARER")
    if not token:
        raise ValueError("Missing application bearer token")
    os.umask(0o077)
    memory = InteractionMemory(DB)
    try:
        run(mode, token, memory, limit)
    finally:
        memory.close()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, TypeError, KeyError, AttributeError) as exc:
        import re
        status = re.match(r"^X read HTTP ([0-9]{3});", str(exc))
        print("WORKER_STOPPED_SAFE " + (status.group(0) if status else type(exc).__name__) +
              "; no publication attempted", flush=True)
        raise SystemExit(1) from None
