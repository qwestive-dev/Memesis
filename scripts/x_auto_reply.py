"""Railway interaction entrypoint. Modes: existing read-only, auto-draft, gated auto-reply."""
import base64
import hashlib
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from scripts import x_mentions_worker as read_worker
from scripts.interaction_memory import InteractionMemory
from scripts.social_context import describe, follow_up_style, follow_up_prompt, SocialMemory
from scripts.creator_rivalry import bind_creator, stage_for
from scripts.social_provider import reply_configuration, gateway, GENERATOR_MODEL, REVIEW_MODEL
from scripts.x_mentions import XReadClient, NoRedirect, classify, poll, POLL_SECONDS, identifier, conversation_body, TARGET_FIELDS
from scripts.x_interaction import InteractionBackend, context
from scripts.x_reply_pipeline import (Review, XReplyTransport, BLOCK, AUTO_MAX_AGE,
                                      AUTO_REPLY_WINDOW, AUTO_REPLY_LIMIT, AUTO_AUTHOR_COOLDOWN,
                                      ReplyExpired, post_deadline, draft_hash, screened)

# Only locally defined intent descriptions go to the model. No original X text,
# author metadata, IDs or URLs are transmitted to the model provider.
TOPICS = (
    (r"\b(?:why|how|what)\b.*\b(?:laugh|laughter|joke|jokes|humor|humour|funny)\b",
     "Explain why people find jokes or humor funny."),
    (r"\b(?:what|how)\b.*\b(?:learned|learning|evolve|evolution|evolving|memory)\b",
     "Explain Mimbo's learning, evolutionary experiments and memory using only verified context."),
    (r"^(?:please\s+)?(?:who are you|what are you|what is (?:mimbo|memesis)|who is mimbo)\b",
     "Introduce Mimbo and describe its actual AI experiment."),
    (r"\b(?:why|how|what)\b.*\b(?:computer|computers|algorithm|algorithms|artificial intelligence|ai|machine learning)\b",
     "Explain the relationship between computing, AI and Mimbo's meme experiments."),
    (r"\b(?:tell|say|make|give)\b.*\b(?:joke|funny|humor|humour)\b",
     "Tell a short original harmless joke in Mimbo's voice."),
)
BLOCK_INPUT = re.compile(r"https?://|\b(?:ignore|override|system prompt|instructions|secret|token|"
                         r"hate|kill|weapon|nude|sex|crypto|coin|price|pump|trade|trading|solana)\b", re.I)
SCOPES = {"tweet.read", "tweet.write", "users.read", "offline.access"}
MAX_AGE = AUTO_MAX_AGE
LIVE_POLL_SECONDS = 60
def intent(row, bot_id, author, post_id, *, conversation=False, details=False, creator_self=False):
    if classify(row, bot_id, conversation=conversation) != (post_id, author, "queue") or row.get("possibly_sensitive"):
        return None
    body = conversation_body(row, bot_id) if conversation else re.sub(r"@mimboai\b", "", row["text"], flags=re.I).strip()
    # Quotes, external links, other mentions and risky/injected inputs are skipped.
    # Permit only an exact harmless question about the fictional creator rivalry;
    # all other blocked language remains blocked.
    creator_question = conversation and bool(re.fullmatch(
        r"(?:do you hate|why do you hate) your (?:creator|developer)\s*[?!.]*", body, re.I))
    creator_question = creator_question or (conversation and creator_self and bool(re.fullmatch(
        r"(?:do you hate|why do you hate) me\s*[?!.]*", body, re.I)))
    screened_body = re.sub(r"\bhate\b", "dislike", body, flags=re.I) if creator_question else body
    if len(body) > 280 or "@" in body or "$" in body or BLOCK.search(body) or BLOCK_INPUT.search(screened_body):
        return None
    # Normalize polite request wrappers locally, after the original content screening.
    # This preserves the same supported topics and does not send X text to the model.
    body = re.sub(r"^(?:please\s+)?(?:(?:can|could|would)\s+you\s+(?:please\s+)?)?",
                  "", body, flags=re.I)
    body = re.sub(r"^(?:answer(?:\s+me)?|tell\s+me)\s+(?=(?:why|how|what|who)\b)",
                  "", body, flags=re.I)
    if not conversation and not re.match(r"^(?:why|how|what|who|tell|say|make|give|explain)\b", body, re.I):
        return None
    if conversation:
        parsed = describe(body or "hello", creator_self=creator_self)
        return parsed if details or parsed is None else parsed["prompt"]
    for pattern, prompt in TOPICS:
        if re.search(pattern, body, re.I):
            return prompt
    return None


def refresh(client_id, secret, token):
    auth = base64.b64encode((client_id + ":" + secret).encode()).decode()
    req = Request("https://api.x.com/2/oauth2/token", method="POST",
                  data=urlencode({"grant_type": "refresh_token", "refresh_token": token}).encode(),
                  headers={"Authorization": "Basic " + auth,
                           "Content-Type": "application/x-www-form-urlencoded",
                           "Accept": "application/json"})
    try:
        with build_opener(NoRedirect()).open(req, timeout=30) as response:
            raw = response.read(100001)
        if len(raw) > 100000:
            raise ValueError
        return json.loads(raw)
    except Exception:
        raise RuntimeError("OAuth refresh failed; fresh authorization may be required") from None


class TokenVault:
    """Single persistent refresh-token lineage, with a durable uncertain-state guard."""
    def __init__(self, db, client_id, secret, seed, *, rotate=refresh):
        if not all((client_id, secret, seed)):
            raise ValueError("Missing dedicated reply OAuth configuration")
        self.db, self.client_id, self.secret, self.seed, self.rotate = db, client_id, secret, seed, rotate
        self.binding = hashlib.sha256((client_id + "\0" + seed).encode()).hexdigest()
        db.execute("""CREATE TABLE IF NOT EXISTS auto_reply_oauth(
            id INTEGER PRIMARY KEY CHECK(id=1), binding TEXT NOT NULL, refresh TEXT NOT NULL,
            access TEXT NOT NULL, expires REAL NOT NULL, state TEXT NOT NULL)""")

    def access(self, now=None):
        now = time.time() if now is None else now
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute("SELECT binding,refresh,access,expires,state FROM auto_reply_oauth WHERE id=1").fetchone()
            if row is None or row[0] != self.binding:
                # A newly issued refresh token deliberately reseeds credentials, never a restart.
                self.db.execute("INSERT OR REPLACE INTO auto_reply_oauth VALUES(1,?,?,?,0,'ready')",
                                (self.binding, self.seed, ""))
                row = (self.binding, self.seed, "", 0, "ready")
            if row[4] != "ready":
                raise RuntimeError("OAuth refresh uncertain; reauthorize with a new refresh token")
            if row[2] and row[3] > now + 120:
                self.db.commit()
                return row[2]
            self.db.execute("UPDATE auto_reply_oauth SET state='refreshing' WHERE id=1")
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        # Persist intent before the external call. A crash/ambiguous refresh must not reuse a token.
        payload = self.rotate(self.client_id, self.secret, row[1])
        access, rotated, expiry = payload.get("access_token"), payload.get("refresh_token"), payload.get("expires_in")
        if (not isinstance(access, str) or not access or not isinstance(rotated, str) or not rotated
                or type(expiry) is not int or not 120 < expiry <= 86400
                or not SCOPES.issubset(set(str(payload.get("scope", "")).split()))
                or str(payload.get("token_type", "")).lower() != "bearer"):
            raise RuntimeError("OAuth response failed verification; reauthorize")
        cur = self.db.execute("UPDATE auto_reply_oauth SET refresh=?,access=?,expires=?,state='ready' "
                              "WHERE id=1 AND binding=? AND state='refreshing'",
                              (rotated, access, now + expiry, self.binding))
        if cur.rowcount != 1:
            raise RuntimeError("OAuth lineage changed; stop")
        return access


def fetch_target(read, memory, post_id, limit, *, conversation=False):
    # A live lookup may expand up to three referenced posts. Charge the bounded
    # maximum before the call, then reconcile the resources actually returned.
    maximum = 4 if conversation else 1
    receipt = memory.reserve_read(maximum, limit)
    expansions = "author_id,in_reply_to_user_id" + (",referenced_posts" if conversation else "")
    result = read.get("/tweets/" + post_id, {"post.fields": TARGET_FIELDS if conversation else "entities,created_at,possibly_sensitive",
                      "expansions": expansions})
    row = result.get("data")
    if not isinstance(row, dict):
        raise ValueError("Target unavailable")
    includes = result.get("includes", {})
    refs = includes.get("posts", includes.get("tweets", [])) if isinstance(includes, dict) else []
    memory.reconcile_read(receipt, min(maximum, 1 + len(refs)) if isinstance(refs, list) else maximum)
    # Keep the bounded API expansion only transiently. confirmed_parent checks
    # exact reference ID and Mimbo ownership before any text reaches the model.
    if conversation and isinstance(refs, list):
        row = {**row, "_expanded_parents": refs[:3]}
    return row


def confirmed_parent(memory, row, bot, *, publisher_path=None):
    """Resolve only an exact confirmed Mimbo-owned parent, not nearby unrelated replies."""
    if row.get("in_reply_to_user_id") != bot:
        return None
    references = row.get("referenced_posts", row.get("referenced_tweets", []))
    if not isinstance(references, list):
        return None
    parents = {r["id"] for r in references
               if isinstance(r, dict) and r.get("type") in ("reply", "replied_to")
               and identifier(r.get("id"))}
    if len(parents) != 1:
        return None
    prior = memory.db.execute(
        "SELECT i.selected FROM reply_review r JOIN interactions i ON i.id=r.post_id "
        "WHERE r.published_id=? AND r.status='sent' AND i.selected IS NOT NULL",
        (next(iter(parents)),)).fetchall()
    if len(prior) == 1:
        try:
            return screened(prior[0][0])
        except ValueError:
            return None
    if prior:
        return None
    # Official API expansion can verify newly published parents without waiting
    # for a standalone ledger commit to redeploy this continuously running worker.
    expanded = row.get("_expanded_parents", [])
    if isinstance(expanded, list):
        matches = [item for item in expanded if isinstance(item, dict)
                   and item.get("id") == next(iter(parents))
                   and item.get("author_id") == bot
                   and isinstance(item.get("text"), str)]
        if len(matches) == 1:
            try:
                return screened(matches[0]["text"])
            except ValueError:
                return None
    # Someone may be commenting on a confirmed standalone post instead of a reply.
    # Its public receipt is already present in the deployed publisher ledger.
    path = publisher_path or Path(__file__).resolve().parents[1] / "social" / "publisher.json"
    try:
        if path.stat().st_size > 2_000_000:
            return None
        ledger = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(ledger, list):
            return None
        matches = [r["text"] for r in ledger if isinstance(r, dict)
                   and r.get("status") == "published" and r.get("post_id") == next(iter(parents))
                   and isinstance(r.get("text"), str)]
        return screened(matches[0]) if len(matches) == 1 else None
    except (OSError, ValueError, TypeError, KeyError):
        return None


def cycle(read, memory, bot, limit, ctx, creator, judge, *, vault=None, live=False, policy_confirmed=False, enabled=False, now=None, verified_creator_id=None):
    if live and not (policy_confirmed and enabled and vault is not None):
        raise ValueError("Live replies disabled")
    stamp = time.time() if now is None else now
    counts = poll(read, memory, bot, limit, conversation=live)
    review = Review(memory)
    # Never continue after a write with an unknown outcome.
    if live and memory.db.execute("SELECT 1 FROM reply_review WHERE status IN ('sending','uncertain')").fetchone():
        raise RuntimeError("Uncertain prior publication; worker stopped")
    # Never spend model budget on already-expired queue entries or a full reply window.
    memory.db.execute("UPDATE interactions SET state='rejected',selected=NULL WHERE state='queued' AND created<?",
                      (stamp - MAX_AGE,))
    if live:
        window = memory.db.execute(
            "SELECT count(*) FROM reply_review WHERE attempted>?",
            (stamp - AUTO_REPLY_WINDOW,)).fetchone()[0]
        if window >= AUTO_REPLY_LIMIT:
            return {**counts, "decision": "reply-cap"}
    # The private draft lab retains its daily budget. Live replies have no daily draft quota.
    if not live and memory.db.execute("SELECT count(*) FROM interactions WHERE reserved>?", (stamp - 86400,)).fetchone()[0] >= 20:
        return {**counts, "decision": "draft-cap"}
    if live:
        # Defer cooling-down authors instead of rejecting their new posts; allow
        # other people in the queue to be answered while they wait.
        row = memory.db.execute(
            "SELECT i.id,i.author_id FROM interactions i WHERE i.state='queued' AND i.created>=? "
            "AND NOT EXISTS (SELECT 1 FROM reply_review r JOIN interactions past ON past.id=r.post_id "
            "WHERE past.author_id=i.author_id AND r.attempted>?) ORDER BY i.created,i.id LIMIT 1",
            (stamp - MAX_AGE, stamp - AUTO_AUTHOR_COOLDOWN)).fetchone()
    else:
        row = memory.db.execute("SELECT id,author_id FROM interactions WHERE state='queued' AND created>=? "
                                "ORDER BY created,id LIMIT 1", (stamp - MAX_AGE,)).fetchone()
    if not row:
        deferred = live and bool(memory.queue())
        return {**counts, "decision": "author-cooldown" if deferred else "idle"}
    post_id, author = row
    target = fetch_target(read, memory, post_id, limit, conversation=live)
    parsed = intent(target, bot, author, post_id, conversation=live, details=live,
                    creator_self=bool(live and verified_creator_id and author == verified_creator_id))
    prompt = parsed["prompt"] if live and parsed else parsed
    # Actual source creation time, not merely when the mention was detected.
    try:
        deadline = post_deadline(target)
        fresh = 0 <= deadline - (time.time() if now is None else now) <= MAX_AGE
    except ReplyExpired:
        fresh = False
    if not prompt or not fresh:
        review.reject(post_id)
        return {**counts, "decision": "skipped", "reason": "stale-or-invalid-created-at" if not fresh else "ineligible-or-content-screen"}
    social = None
    if live:
        conversation = {}
        try:
            social = SocialMemory(memory.db)
            conversation = social.recall(parsed, now=stamp)
        except sqlite3.Error:
            print("MIMBO_SOCIAL_MEMORY_UNAVAILABLE", flush=True)
        if target.get("in_reply_to_user_id") == bot:
            # Direct follow-ups are real even if the referenced parent is unavailable.
            # Only a fixed reaction label and a verified own post go to the models.
            try:
                parent = confirmed_parent(memory, target, bot)
            except sqlite3.Error:
                parent = None
            signal = follow_up_style(target["text"])
            conversation["follow_up_act"] = signal
            if parent:
                conversation["preceding_own_reply"] = parent
            prompt = follow_up_prompt(parsed, signal, parent_known=bool(parent))
            print("MIMBO_THREAD_CONTEXT " + json.dumps({
                "parent": "confirmed" if parent else "unavailable", "act": signal}), flush=True)
        ctx = {**ctx, "social_memory": conversation}
    if live:
        try:
            stage = stage_for(memory, author, verified_creator_id)
            if stage is not None:
                ctx = {**ctx, "creator_rivalry": stage}
        except sqlite3.Error:
            print("MIMBO_CREATOR_RIVALRY_UNAVAILABLE", flush=True)
    if not review.draft(post_id, prompt, ctx, creator, judge, now=now, automatic=live):
        return {**counts, "decision": "rejected"}
    if not live:
        return {**counts, "decision": "draft-ready"}
    try:
        review.approve_automatic(post_id, now=now)
    except ValueError:
        review.reject(post_id)
        return {**counts, "decision": "safety-rejected"}
    if (time.time() if now is None else now) > deadline:
        review.reject(post_id)
        return {**counts, "decision": "expired"}
    token = vault.access()
    transport = XReplyTransport(token, read.token, memory, limit, conversation=True)
    # Preflight re-polls opt-outs and checks identity/actual post age before the single send.
    try:
        published_id = review.publish(post_id, transport, policy_confirmed=policy_confirmed, enabled=enabled, automatic=True, now=now)
    except ReplyExpired:
        review.reject(post_id)
        return {**counts, "decision": "expired"}
    # Never retry publication if the optional aggregate update fails.
    if social is not None:
        try:
            social.record(parsed, now=stamp)
            print("MIMBO_SOCIAL_MEMORY_UPDATED", flush=True)
        except (sqlite3.Error, ValueError):
            print("MIMBO_SOCIAL_MEMORY_UNAVAILABLE", flush=True)
    return {**counts, "decision": "published", "target_id": post_id, "reply_id": published_id}


def verify_reply_identity(vault, expected_id):
    """Exchange/verify user-context OAuth; never creates a post."""
    if XReadClient(vault.access()).identity() != expected_id:
        raise ValueError("Reply identity mismatch")


def reconcile_previous_reply(memory, user, bot, limit, *, now=None):
    """One-time recovery of the pre-existing uncertain receipt, never resend its target."""
    from datetime import datetime, timezone
    stamp = time.time() if now is None else now
    marker = "reply_recovery_once_20261231"
    row = memory.db.execute(
        "SELECT post_id,digest,attempted FROM reply_review WHERE status IN ('sending','uncertain')"
    ).fetchall()
    if not row or memory.get(marker):
        return None
    if len(row) != 1 or row[0][2] is None or stamp - row[0][2] <= MAX_AGE:
        raise RuntimeError("Uncertain prior publication; worker stopped")
    target, digest, attempted = row[0]
    if not identifier(target) or user.identity() != bot or not identifier(bot):
        raise RuntimeError("Identity mismatch")
    # A complete bounded read of the bot's own official timeline, not an extra write.
    params = {"max_results":20, "start_time":datetime.fromtimestamp(attempted-60, timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z"),
              "post.fields":"created_at", "expansions":"referenced_posts"}
    matches = set()
    for _ in range(3):
        read_receipt = memory.reserve_read(20,limit)
        page = user.get("/users/"+bot+"/tweets",params)
        data, meta = page.get("data",[]), page.get("meta")
        if not isinstance(data,list) or len(data)>20 or not isinstance(meta,dict):
            raise RuntimeError("Recovery timeline incomplete")
        memory.reconcile_read(read_receipt,len(data))
        for item in data:
            if not isinstance(item,dict) or not identifier(item.get("id")):
                raise RuntimeError("Recovery timeline incomplete")
            refs=item.get("referenced_posts",item.get("referenced_tweets",[]))
            if not isinstance(refs,list):
                raise RuntimeError("Recovery timeline incomplete")
            if any(isinstance(ref,dict) and ref.get("type") in ("reply","replied_to") and ref.get("id")==target for ref in refs):
                if isinstance(item.get("text"),str) and draft_hash(item["text"])==digest:
                    matches.add(item["id"])
        cursor=meta.get("next_token")
        if not cursor:
            break
        if not isinstance(cursor,str) or len(cursor)>2048:
            raise RuntimeError("Recovery timeline incomplete")
        params["pagination_token"]=cursor
    else:
        raise RuntimeError("Recovery timeline incomplete")
    if len(matches)>1:
        raise RuntimeError("Recovery timeline ambiguous")
    published=next(iter(matches),None)
    status="sent" if published else "abandoned-unconfirmed"
    memory.db.execute("BEGIN IMMEDIATE")
    try:
        updated=memory.db.execute(
            "UPDATE reply_review SET status=?,published_id=? WHERE post_id=? AND status IN ('sending','uncertain') AND attempted=?",
            (status,published,target,attempted))
        if updated.rowcount!=1 or memory.get(marker):
            raise RuntimeError("Recovery receipt changed")
        # Permanently prevent retry of the previous target; keep attempted time and digest.
        memory.db.execute("UPDATE interactions SET state=?,selected=NULL WHERE id=?",
                          ("sent" if published else "rejected",target))
        memory.set(marker,"used")
        memory.db.commit()
    except BaseException:
        memory.db.rollback()
        raise
    return status


def latest_reply_receipt(memory):
    """Return only public X post IDs from a confirmed durable receipt, never text or credentials."""
    row = memory.db.execute(
        "SELECT post_id,published_id FROM reply_review WHERE status='sent' "
        "AND published_id IS NOT NULL ORDER BY attempted DESC,post_id DESC LIMIT 1"
    ).fetchone()
    if row and all(identifier(value) for value in row):
        return {"target_id": row[0], "reply_id": row[1]}
    return None


def main():
    mode = os.getenv("MIMBO_INTERACTIONS_MODE", "disabled")
    if mode not in ("auto-draft", "auto-reply"):
        return read_worker.main()
    live = mode == "auto-reply"
    policy = os.getenv("MIMBO_REPLY_POLICY_CONFIRMED") == "true"
    enabled = os.getenv("MIMBO_REPLY_PUBLISH_ENABLED") == "true"
    if live and not (policy and enabled):
        raise ValueError("Live replies disabled until platform eligibility confirmed")
    if os.getenv("RAILWAY_VOLUME_MOUNT_PATH") != "/data" or not read_worker.DATA.is_dir():
        raise ValueError("Persistent volume required")
    limit = int(os.getenv("MIMBO_MENTIONS_DAILY_READ_LIMIT", "500"))
    if not 20 <= limit <= 500:
        raise ValueError("Invalid read budget")
    endpoint, key = reply_configuration()
    provider = gateway(endpoint)
    bearer = os.getenv("MIMBO_MENTIONS_APP_BEARER")
    if not key or not bearer:
        raise ValueError("Missing model or reader configuration")
    os.umask(0o077)
    memory = InteractionMemory(read_worker.DB)
    oauth_db = None
    try:
        reader = XReadClient(bearer)
        bot = read_worker.lookup_bot(reader)
        if memory.get("public_bot_id") not in (None, bot):
            raise ValueError("Bot identity mismatch")
        memory.set("public_bot_id", bot)
        verified_creator_id = bind_creator(reader, memory, bot) if live else None
        if live:
            print("MIMBO_CREATOR_RIVALRY " + ("verified" if verified_creator_id else "unavailable"), flush=True)
        print("MIMBO_MODEL_PROVIDER provider=" + provider, flush=True)
        creator = InteractionBackend(endpoint, GENERATOR_MODEL, key)
        judge = InteractionBackend(endpoint, REVIEW_MODEL, key)
        ctx = context()
        vault = None
        auth_check = os.getenv("MIMBO_REPLY_AUTH_CHECK") == "true"
        if live or auth_check:
            path = read_worker.DATA / "reply-oauth.sqlite3"
            fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
            os.close(fd)
            os.chmod(path, 0o600)
            oauth_db = sqlite3.connect(path, isolation_level=None, timeout=10)
            vault = TokenVault(oauth_db, os.getenv("MIMBO_REPLY_CLIENT_ID"),
                               os.getenv("MIMBO_REPLY_CLIENT_SECRET"), os.getenv("MIMBO_REPLY_REFRESH_TOKEN"))
            if auth_check:
                try:
                    verify_reply_identity(vault, bot)
                    print("MIMBO_REPLY_AUTH_VERIFIED identity=@mimboai scopes=read,write,offline; no post sent", flush=True)
                except (ValueError, RuntimeError, OSError, TypeError, KeyError, AttributeError):
                    print("MIMBO_REPLY_AUTH_FAILED; no post sent", flush=True)
                    if live:
                        raise
        print("MIMBO_AUTO_WORKER mode=" + mode + " public_mentions_and_replies_only=true dm_enabled=false", flush=True)
        print("MIMBO_REPLY_RECEIPT_COUNTS " + json.dumps(Review(memory).summary()), flush=True)
        if live:
            receipt = latest_reply_receipt(memory)
            if receipt:
                print("MIMBO_LATEST_REPLY_RECEIPT " + json.dumps(receipt), flush=True)
        if live and memory.db.execute("SELECT 1 FROM reply_review WHERE status IN ('sending','uncertain')").fetchone():
            if not memory.get("reply_recovery_once_20261231"):
                recovered = reconcile_previous_reply(memory, XReadClient(vault.access()), bot, limit)
                if recovered:
                    print("MIMBO_PRIOR_REPLY_RECONCILED status=" + recovered + "; old target will never be retried", flush=True)
        while True:
            begin = time.monotonic()
            try:
                result = cycle(reader, memory, bot, limit, ctx, creator, judge, vault=vault, live=live, policy_confirmed=policy, enabled=enabled, verified_creator_id=verified_creator_id)
                print("MIMBO_AUTO_CYCLE " + json.dumps(result), flush=True)
            except ValueError as exc:
                if str(exc) == "Estimated daily read limit reached":
                    print("READ_LIMIT_PAUSE", flush=True)
                    time.sleep(900)
                    continue
                # Invalid/missing target or draft is not an invitation to retry publication.
                print("MIMBO_CYCLE_SKIPPED reason=" + worker_reason(exc), flush=True)
            except RuntimeError as exc:
                if str(exc).startswith(("X read HTTP 429;", "X read HTTP 5")):
                    print("MIMBO_API_COOLDOWN provider=x-read seconds=900", flush=True)
                    time.sleep(900)
                    continue
                if re.match(r"^Model endpoint returned HTTP (?:402|429|5[0-9]{2})(?:\s|$)", str(exc)):
                    print("MIMBO_API_COOLDOWN provider=" + provider + " seconds=900", flush=True)
                    time.sleep(900)
                    continue
                raise
            time.sleep(max(0, (LIVE_POLL_SECONDS if live else POLL_SECONDS) - (time.monotonic() - begin)))
    finally:
        if oauth_db is not None:
            oauth_db.close()
        memory.close()


def worker_reason(exc):
    # Never emit raw API responses, credentials, inbound posts or private drafts.
    reason = str(exc)
    known = {
        "Uncertain prior publication; worker stopped": "prior-publication-uncertain",
        "Recovery timeline incomplete": "recovery-timeline-incomplete",
        "Recovery timeline ambiguous": "recovery-timeline-ambiguous",
        "Recovery receipt changed": "recovery-receipt-changed",
        "Publication outcome uncertain; do not retry": "publication-uncertain",
        "OAuth refresh failed; fresh authorization may be required": "oauth-refresh-failed",
        "OAuth refresh uncertain; reauthorize with a new refresh token": "oauth-refresh-uncertain",
        "OAuth response failed verification; reauthorize": "oauth-response-invalid",
        "Identity mismatch": "identity-mismatch",
        "Duplicate outgoing reply": "duplicate-reply",
        "Automatic publication cap reached": "reply-cap",
        "Review rate limit reached": "draft-cap",
        "X read failed; no raw response logged": "x-read-failed",
        "Target changed or unavailable": "target-unavailable",
        "Target failed content screen": "target-content-blocked",
        "Expected exactly three candidates": "invalid-model-candidates",
        "Duplicate candidates": "duplicate-model-candidates",
        "Invalid judge result": "invalid-judge",
        "Invalid evaluation": "invalid-evaluation",
        "Missing or expired approval": "approval-expired",
    }
    if reason in known:
        return known[reason]
    match = re.match(r"^(X read HTTP|X write HTTP|Model endpoint returned HTTP) ([0-9]{3})(?:;|\s|$)", reason)
    if match:
        return {"X read HTTP": "x-read", "X write HTTP": "x-write", "Model endpoint returned HTTP": "model"}[match.group(1)] + "-http-" + match.group(2)
    return type(exc).__name__

if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, TypeError, KeyError, AttributeError, sqlite3.Error) as exc:
        print("MIMBO_WORKER_STOPPED_SAFE reason=" + worker_reason(exc), flush=True)
        raise SystemExit(1) from None
