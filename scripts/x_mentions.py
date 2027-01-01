"""Explicitly enabled, read-only X mentions collector; no LLM calls or publishing."""
import argparse
import json
import os
import re
import time
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from scripts.interaction_memory import InteractionMemory

POLL_SECONDS = 120
BASE = "https://api.x.com/2"
USERNAME = "mimboai"
PAGE_SIZE = 20
MAX_PAGES = 3
# Explicit field selection matters for replies that have no visible @mention.
MENTION_FIELDS = "author_id,entities,created_at,in_reply_to_user_id"
TARGET_FIELDS = MENTION_FIELDS + ",possibly_sensitive,referenced_posts"
HANDLE = re.compile(r"@mimboai\b", re.I)


def conversation_body(row, bot_id):
    """Strip the bot's address and automatic leading recipient tags on direct replies."""
    body = HANDLE.sub("", row["text"])
    if row.get("in_reply_to_user_id") == bot_id:
        body = re.sub(r"^\s*(?:@[A-Za-z0-9_]{1,15}\b[\s,]*)+", "", body)
    return body.strip(" \t\r\n,:;–—")


def explicitly_addressed(text):
    """Accept natural direct summons, not incidental third-person references."""
    if re.match(r"^\s*(?:(?:hey|hi|hello|yo|sup|gm|gn|good morning|good evening|good night)[\s,!:]+)?@mimboai\b", text, re.I):
        return True
    # A conversational request ending with a vocative, even without a question mark.
    if re.search(r"@mimboai\s*[?!.,…]*\s*$", text, re.I):
        return bool(re.search(r"\?|\b(?:you|your|please|reply|answer|say|tell me|explain|thoughts|respond|hello|hey|hi|yo|sup|gm|gn)\b", text, re.I))
    # Mid-sentence vocatives and direct requests (e.g. "please @mimboai answer me").
    return bool(re.search(
        r"(?:[,!:]\s*@mimboai\b[\s,!:]+(?:you|your|are|can|could|would|do|what|why|how|tell|please|say|answer|reply|respond)\b"
        r"|\b(?:please|can|could|would)\s+@mimboai\b\s+(?:answer|reply|respond|explain|tell|say|help|give|make)\b)", text, re.I))


def identifier(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[1-9][0-9]{0,18}", value))


def classify(row, bot_id, *, conversation=False):
    post_id, author = row.get("id"), row.get("author_id")
    if not identifier(post_id) or not identifier(author):
        raise ValueError("Malformed post identity")
    if author == bot_id:
        return post_id, author, "ignore"
    text = row.get("text")
    if not isinstance(text, str):
        raise ValueError("Malformed post body")
    mentions = row.get("entities", {}).get("mentions", [])
    addressed = row.get("in_reply_to_user_id") == bot_id or any(
        isinstance(m, dict) and m.get("username", "").casefold() == USERNAME for m in mentions)
    if not addressed:
        return post_id, author, "ignore"
    cleaned = conversation_body(row, bot_id).casefold()
    if re.fullmatch(r"(?:please\s+)?(?:stop(?:\s+replying(?:\s+to\s+me)?)?|unsubscribe|opt[ -]out|do not reply(?:\s+to\s+me)?|don't reply(?:\s+to\s+me)?)(?:[.!\s]*)", cleaned):
        return post_id, author, "opt-out"
    # Direct replies are opted-in even if X omits the account's tag from the text.
    if conversation:
        if row.get("in_reply_to_user_id") == bot_id or explicitly_addressed(text):
            return post_id, author, "queue"
        return post_id, author, "ignore"
    # Candidate queue only, never authorization to publish. Require clear direct solicitation.
    if "?" not in cleaned and not re.match(r"^(?:please\s+)?(?:reply|answer|tell me|explain|say)\b", cleaned):
        return post_id, author, "ignore"
    return post_id, author, "queue"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class XReadClient:
    def __init__(self, token):
        if not token:
            raise ValueError("Missing separate user-context read token")
        self.token = token

    def get(self, path, params=None):
        url = BASE + path + ("?" + urlencode(params) if params else "")
        try:
            with build_opener(NoRedirect()).open(Request(url, headers={
                "Authorization": "Bearer " + self.token, "Accept": "application/json"
            }), timeout=30) as res:
                body = res.read(1_000_001)
            if len(body) > 1_000_000:
                raise ValueError("Response too large")
            value = json.loads(body)
            if not isinstance(value, dict) or value.get("errors"):
                raise ValueError("API returned an incomplete response")
            return value
        except HTTPError as exc:
            raise RuntimeError(f"X read HTTP {exc.code}; no raw response logged") from None
        except Exception:
            raise RuntimeError("X read failed; no raw response logged") from None

    def identity(self):
        data = self.get("/users/me").get("data", {})
        if data.get("username", "").casefold() != USERNAME or not identifier(data.get("id")):
            raise ValueError("Token is not for @mimboai")
        return data["id"]


def poll(client, memory, bot_id, daily_limit=500, *, conversation=False):
    if not identifier(bot_id):
        raise ValueError("Invalid bot ID")
    cursor = memory.get("since_id")
    start = memory.get("start_time")
    if not cursor and not start:
        start = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        memory.set("start_time", start)
    params = {"max_results": PAGE_SIZE,
              "post.fields": MENTION_FIELDS,
              "expansions": "author_id,in_reply_to_user_id",
              **({"since_id": cursor} if cursor else {"start_time": start})}
    records, next_token = [], None
    for _ in range(MAX_PAGES):
        receipt = memory.reserve_read(PAGE_SIZE, daily_limit)
        response = client.get(f"/users/{bot_id}/mentions", params)
        if response.get("errors"):
            raise ValueError("Incomplete X response")
        data = response.get("data", [])
        if not isinstance(data, list) or len(data) > PAGE_SIZE or not isinstance(response.get("meta"), dict):
            raise ValueError("Malformed X response")
        memory.reconcile_read(receipt, len(data))
        records.extend(classify(row, bot_id, conversation=conversation) for row in data)
        next_token = response["meta"].get("next_token")
        if not next_token:
            break
        if not isinstance(next_token, str) or len(next_token) > 2048:
            raise ValueError("Invalid page token")
        params["pagination_token"] = next_token
    if next_token:
        raise ValueError("Backlog exceeds bounded page limit; cursor not advanced")
    # Sort oldest first; apply opt-outs before any queued records in the same batch.
    records.sort(key=lambda x: (x[2] != "opt-out", int(x[0])))
    latest = max((r[0] for r in records), key=int, default=cursor)
    memory.ingest(records, latest)
    counts = {"read":len(records), "queue":len(memory.queue()), "opt_out":sum(r[2]=="opt-out" for r in records)}
    if conversation:
        counts.update(eligible=sum(r[2]=="queue" for r in records),
                      ignored=sum(r[2]=="ignore" for r in records))
    return counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", default="runs/interaction/private.sqlite3")
    p.add_argument("--watch", action="store_true")
    p.add_argument("--daily-read-limit", type=int, default=500)
    a = p.parse_args()
    if os.getenv("MIMBO_MENTIONS_READ_ENABLED") != "true":
        raise SystemExit("Read collection disabled. No API call.")
    if not 20 <= a.daily_read_limit <= 5000:
        raise SystemExit("Set a bounded daily read limit from 20 to 5000.")
    memory = InteractionMemory(a.db)
    try:
        client = XReadClient(os.getenv("MIMBO_MENTIONS_ACCESS_TOKEN"))
        bot = client.identity()
        while True:
            print(json.dumps(poll(client, memory, bot, a.daily_read_limit)), flush=True)
            if not a.watch:
                break
            time.sleep(POLL_SECONDS)
    except (ValueError, RuntimeError, OSError, TypeError, KeyError):
        raise SystemExit("Read collector stopped safely; inspect configuration privately.") from None
    finally:
        memory.close()


if __name__ == "__main__":
    main()
