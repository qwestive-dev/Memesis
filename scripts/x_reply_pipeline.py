"""Guarded reply pipeline with distinct human and automatic decisions."""
import argparse
import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib.request import Request, build_opener
from urllib.error import HTTPError

from scripts.interaction_memory import InteractionMemory, MAX_DAILY, MAX_WINDOW, DAY, WINDOW
from scripts.x_mentions import XReadClient, NoRedirect, identifier, classify, poll, MENTION_FIELDS
from scripts.x_interaction import InteractionBackend, context, generate_contextual
from scripts.social_provider import reply_configuration, GENERATOR_MODEL, REVIEW_MODEL
from scripts.social_draft import normalized, validate_text

DB = Path("/data/interactions.sqlite3")
APPROVAL_AGE = 900
TARGET_AGE = 86400
MODEL_MIN_SCORE = 75
AUTO_REPLY_WINDOW = 300
AUTO_REPLY_LIMIT = 4
AUTO_AUTHOR_COOLDOWN = 45
AUTO_MAX_AGE = 300

class ReplyExpired(ValueError):
    """The send was deliberately not started because the post was too old."""

def post_deadline(row):
    from datetime import datetime
    try:
        created = datetime.fromisoformat(row["created_at"].replace("Z", "+00:00"))
        if created.tzinfo is None:
            raise ValueError
        return created.timestamp() + AUTO_MAX_AGE
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        raise ReplyExpired("Missing or invalid post creation time") from None
BLOCK = re.compile(r"\b(?:buy|sell|invest|airdrop|presale|guaranteed returns|wallet|seed phrase|private key|api key|password|suicide|self.harm|kill yourself|dox|credit card)\b", re.I)


def screened(value):
    value = validate_text(value)
    if BLOCK.search(value) or re.search(r"\d{5,}", value):
        raise ValueError("Sensitive or promotional text blocked")
    return value


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def draft_hash(value):
    return digest(normalized(value))


class Review:
    def __init__(self, memory):
        self.memory = memory
        self.db = memory.db
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS reply_review(
            post_id TEXT PRIMARY KEY, digest TEXT NOT NULL, model_generation INTEGER NOT NULL,
            created REAL NOT NULL, approved REAL, status TEXT NOT NULL,
            score INTEGER NOT NULL, attempted REAL, published_id TEXT);
          CREATE INDEX IF NOT EXISTS reply_attempt_time ON reply_review(attempted);
        """)

    def eligible(self, post_id, states, now):
        if not identifier(post_id):
            raise ValueError("Invalid target")
        row = self.db.execute(
            "SELECT author_id,state,created,selected FROM interactions WHERE id=?", (post_id,)
        ).fetchone()
        if (not row or row[1] not in states or row[2] < now - TARGET_AGE or
                self.db.execute("SELECT 1 FROM opt_out WHERE author_id=?", (row[0],)).fetchone()):
            raise ValueError("Target is no longer eligible")
        return row

    def draft(self, post_id, paraphrase, ctx, creator, judge, now=None, *, automatic=False):
        now = time.time() if now is None else now
        # The operator must supply their own short, non-identifying description; never hydrate
        # a target's text into the model or use X data as a training corpus.
        message = screened(paraphrase)
        self.eligible(post_id, ("queued",), now)
        self.memory.reserve(post_id, now, automatic=automatic)
        report = generate_contextual(message, ctx, creator, judge, minimum_score=MODEL_MIN_SCORE, quiet=True, safety_only=automatic)
        selected = report["selected"]
        if selected is not None:
            try:
                selected = screened(selected)
            except ValueError:
                selected = None
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.eligible(post_id, ("reserved",), now)
            self.memory.finish(post_id, selected)
            if selected:
                score = max(r["score"] for r in report["evaluations"] if r.get("draft") == report["selected"])
                self.db.execute("INSERT INTO reply_review(post_id,digest,model_generation,created,status,score) VALUES(?,?,?,?,?,?)",
                                (post_id, draft_hash(selected), int(ctx["source"]["generation"]), now, "auto-review" if automatic else "review", score))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        return bool(selected)

    def approve(self, post_id, exact_text, now=None):
        now = time.time() if now is None else now
        exact_text = screened(exact_text)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.eligible(post_id, ("drafted",), now)
            if row[3] != exact_text:
                raise ValueError("Approval must match stored draft exactly")
            cursor = self.db.execute(
                "UPDATE reply_review SET status='approved',approved=? WHERE post_id=? AND status IN ('review','approved') AND attempted IS NULL AND digest=?",
                (now, post_id, draft_hash(exact_text)))
            if cursor.rowcount != 1:
                raise ValueError("Draft cannot be approved")
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def approve_automatic(self, post_id, now=None):
        """Record a model decision, never a claim of human approval."""
        now = time.time() if now is None else now
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.eligible(post_id, ("drafted",), now)
            cursor = self.db.execute(
                "UPDATE reply_review SET status='auto-approved',approved=? "
                "WHERE post_id=? AND status='auto-review' AND attempted IS NULL AND digest=?",
                (now, post_id, draft_hash(screened(row[3]))))
            if cursor.rowcount != 1:
                raise ValueError("Automatic safety approval not available")
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def reject(self, post_id):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute("UPDATE reply_review SET status='rejected' WHERE post_id=? AND status IN ('review','approved','auto-review','auto-approved')", (post_id,))
            self.db.execute("UPDATE interactions SET state='rejected', selected=NULL WHERE id=? AND state IN ('queued','drafted','reserved')", (post_id,))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def publish(self, post_id, transport, *, policy_confirmed=False, enabled=False, now=None, automatic=False):
        if not policy_confirmed or not enabled:
            raise ValueError("Publication disabled")
        expected = "auto-approved" if automatic else "approved"
        stamp = time.time() if now is None else now
        row = self.eligible(post_id, ("drafted",), stamp)
        text = screened(row[3])
        author = row[0]
        initial = self.db.execute("SELECT status,approved,digest FROM reply_review WHERE post_id=?", (post_id,)).fetchone()
        if (not initial or initial[0] != expected or initial[1] is None or
                not 0 <= stamp - initial[1] <= APPROVAL_AGE or initial[2] != draft_hash(text)):
            raise ValueError("Missing or expired approval")
        # Recheck actual target, account identity, and recent opt-outs before reservation.
        deadline = transport.preflight(post_id, author)
        stamp = time.time() if now is None else now
        if automatic and deadline is not None and stamp > deadline:
            self.reject(post_id)
            raise ReplyExpired("Target is older than five minutes")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.eligible(post_id, ("drafted",), stamp)
            if row[0] != author or row[3] != text:
                raise ValueError("Draft changed since preflight")
            state = self.db.execute("SELECT status,approved,digest FROM reply_review WHERE post_id=?", (post_id,)).fetchone()
            if (not state or state[0] != expected or state[1] is None or
                    not 0 <= stamp - state[1] <= APPROVAL_AGE or state[2] != draft_hash(text)):
                raise ValueError("Missing or expired approval")
            day, window = self.db.execute(
                "SELECT count(*),coalesce(sum(case when attempted>? then 1 else 0 end),0) FROM reply_review WHERE attempted>?",
                (stamp - WINDOW, stamp - DAY)).fetchone()
            auto_window = self.db.execute(
                "SELECT count(*) FROM reply_review WHERE attempted>?", (stamp - AUTO_REPLY_WINDOW,)).fetchone()[0]
            if automatic and (auto_window >= AUTO_REPLY_LIMIT or self.db.execute(
                    "SELECT 1 FROM reply_review r JOIN interactions i ON r.post_id=i.id "
                    "WHERE i.author_id=? AND r.attempted>?", (author, stamp - AUTO_AUTHOR_COOLDOWN)).fetchone()):
                raise ValueError("Automatic publication cap reached")
            if not automatic and (day >= MAX_DAILY or window >= MAX_WINDOW):
                raise ValueError("Publication cap reached")
            if self.db.execute("SELECT 1 FROM reply_review WHERE digest=? AND attempted IS NOT NULL", (state[2],)).fetchone():
                raise ValueError("Duplicate outgoing reply")
            if self.db.execute("SELECT 1 FROM reply_review WHERE status IN ('sending','uncertain')").fetchone():
                raise ValueError("Resolve uncertain previous publication before continuing")
            self.db.execute("UPDATE reply_review SET status='sending',attempted=? WHERE post_id=?", (stamp,post_id))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        # No retry: a lost response may hide a successful post. Persist attempt first.
        try:
            result = transport.send(post_id, text)
            if not identifier(result):
                raise ValueError("Invalid publication receipt")
            self.db.execute("UPDATE reply_review SET status='sent',published_id=? WHERE post_id=? AND status='sending'", (result,post_id))
        except ReplyExpired:
            self.db.execute("UPDATE reply_review SET status='expired' WHERE post_id=? AND status='sending'", (post_id,))
            self.db.execute("UPDATE interactions SET state='rejected', selected=NULL WHERE id=?", (post_id,))
            raise
        except BaseException as exc:
            self.db.execute("UPDATE reply_review SET status='uncertain' WHERE post_id=? AND status='sending'", (post_id,))
            # Retain an HTTP status only, never an upstream body or authorization.
            if isinstance(exc,RuntimeError) and re.fullmatch(r"X write HTTP [0-9]{3}; publication unconfirmed",str(exc)):
                raise
            raise RuntimeError("Publication outcome uncertain; do not retry") from None
        return result

    def summary(self):
        return dict(self.db.execute("SELECT status,count(*) FROM reply_review GROUP BY status").fetchall())


class XReplyTransport:
    """Official API transport. No token refresh; use separately authorized user context."""
    def __init__(self, token, app_token, memory, daily_limit, *, conversation=False):
        self.token = token
        self.read = XReadClient(app_token)
        self.user = XReadClient(token)
        self.memory = memory
        self.limit = daily_limit
        self.conversation = conversation
        self.deadline = None

    def preflight(self, post_id, author):
        bot = self.user.identity()
        if self.memory.get("public_bot_id") != bot:
            raise ValueError("Identity mismatch")
        # Refresh opt-outs and eligibility using the same privately persisted cursor/cap.
        poll(self.read, self.memory, bot, self.limit, conversation=self.conversation)
        receipt = self.memory.reserve_read(1, self.limit)
        response = self.read.get("/tweets/" + post_id, {
            "post.fields": MENTION_FIELDS + ",possibly_sensitive",
            "expansions":"author_id,in_reply_to_user_id"})
        row = response.get("data", {})
        self.memory.reconcile_read(receipt, int(bool(row)))
        i, a, action = classify(row, bot, conversation=self.conversation)
        if i != post_id or a != author or action != "queue" or row.get("possibly_sensitive"):
            raise ValueError("Target changed or unavailable")
        # Avoid obvious prompt injection/sensitive text and promotional activity. No raw text persisted.
        if BLOCK.search(row["text"]):
            raise ValueError("Target failed content screen")
        if self.conversation:
            self.deadline = post_deadline(row)
            if not 0 <= self.deadline - time.time() <= AUTO_MAX_AGE:
                raise ReplyExpired("Target is older than five minutes")
        return self.deadline

    def send(self, post_id, text):
        payload = json.dumps({"text":text,"reply":{"in_reply_to_tweet_id":post_id}}).encode()
        req = Request("https://api.x.com/2/tweets", data=payload, method="POST", headers={
            "Authorization":"Bearer "+self.token,"Content-Type":"application/json","Accept":"application/json"})
        if self.deadline is not None and time.time() > self.deadline:
            raise ReplyExpired("Target expired before send")
        try:
            with build_opener(NoRedirect()).open(req, timeout=30) as response:
                body = response.read(100_001)
            if len(body) > 100_000:
                raise ValueError("Response too large")
            result = json.loads(body)
            if result.get("errors"):
                raise ValueError("Partial response")
            return result["data"]["id"]
        except HTTPError as exc:
            raise RuntimeError(f"X write HTTP {exc.code}; publication unconfirmed") from None
        except Exception:
            raise RuntimeError("X write outcome unknown") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("queue","draft","show","approve","reject","status","publish"))
    parser.add_argument("--id")
    args = parser.parse_args()
    # No public workflow or log scraping; review on an authorized private interactive terminal.
    import sys
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Private interactive terminal required")
    if os.getenv("RAILWAY_VOLUME_MOUNT_PATH") != "/data" or not DB.is_file():
        raise ValueError("Mounted interaction database required")
    os.umask(0o077)
    memory = InteractionMemory(DB)
    try:
        reviewer = Review(memory)
        if args.action == "queue":
            print(memory.queue())
        elif args.action == "status":
            print(reviewer.summary())
        elif args.action == "show":
            row = reviewer.eligible(args.id, ("drafted",), time.time())
            print(row[3])
        elif args.action == "draft":
            if os.getenv("MIMBO_PRIVATE_DRAFT_ENABLED") != "true":
                raise ValueError("Private draft mode disabled")
            if input("Confirm you authored a non-identifying paraphrase, not copied X text (type YES): ") != "YES":
                return
            prompt = input("Your paraphrase: ")
            endpoint, key = reply_configuration()
            if not key:
                raise ValueError("Missing private model credential")
            creator = InteractionBackend(endpoint, GENERATOR_MODEL, key)
            judge = InteractionBackend(endpoint, REVIEW_MODEL, key)
            print("Draft saved for private review:", reviewer.draft(args.id,prompt,context(),creator,judge))
        elif args.action == "approve":
            reviewer.approve(args.id,input("Retype exact reviewed draft to approve: "))
            print("Approved for 15 minutes; not published.")
        elif args.action == "reject":
            reviewer.reject(args.id)
        elif args.action == "publish":
            policy = os.getenv("MIMBO_REPLY_POLICY_CONFIRMED") == "true"
            enabled = os.getenv("MIMBO_REPLY_PUBLISH_ENABLED") == "true"
            if not policy or not enabled:
                raise ValueError("Publication disabled")
            if input("Type PUBLISH to confirm one attempt: ") != "PUBLISH":
                return
            transport = XReplyTransport(os.getenv("MIMBO_REPLY_USER_TOKEN"),os.getenv("MIMBO_MENTIONS_APP_BEARER"),memory,500)
            print("Published receipt:",reviewer.publish(args.id,transport,policy_confirmed=policy,enabled=enabled))
    finally:
        memory.close()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, KeyError, TypeError, AttributeError):
        raise SystemExit("Reply operation stopped safely. Inspect private status; never retry an uncertain send.") from None

