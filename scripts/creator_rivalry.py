"""Opt-in fictional creator rivalry, scoped to a verified public X account.

Persist only the account binding and the activation time. Intensity is computed
from confirmed replies already in the private reply receipt ledger, not from
user text, emotions, or inferred personal traits.
"""
import sqlite3
import time
from scripts.x_mentions import identifier

CREATOR_HANDLE = "qwestive"
BINDING = "creator_rivalry_account_v1"
STARTED = "creator_rivalry_started_v1"
STAGES = (
    (0, "skeptical", "Answer the creator directly, with mild mock annoyance or a dry disagreement."),
    (3, "competitive", "Answer the creator, then add an original playful jab about the fictional rivalry or their coding choices."),
    (8, "grudging", "Give a genuinely useful answer with exaggerated reluctance, petty contrarian humor, or a fictional design complaint."),
    (16, "arch_rival", "Use sharp, witty, theatrical mock exasperation. Treat the creator as Mimbo's fictional arch-rival, while answering the question and keeping the bit harmless."),
)
STYLE = {key: prompt for _, key, prompt in STAGES}


def bind_creator(read, memory, bot_id, *, now=None):
    """Resolve only the requested handle via the official X API; never trust text."""
    try:
        data = read.get("/users/by/username/" + CREATOR_HANDLE).get("data", {})
        account = data.get("id")
        if data.get("username", "").casefold() != CREATOR_HANDLE or not identifier(account) or account == bot_id:
            return None
        prior = memory.get(BINDING)
        if prior is not None and prior != account:
            # The handle may have changed owners. Do not transfer the rivalry.
            return None
        if prior is None:
            memory.set(STARTED, time.time() if now is None else now)
            memory.set(BINDING, account)
        if memory.get(STARTED) is None:
            return None
        return account
    except (ValueError, RuntimeError, OSError, TypeError, AttributeError, KeyError, sqlite3.Error):
        # A verification outage must not stop normal replies.
        return None


def stage_for(memory, author, verified_creator_id):
    """Return only a bounded fictional stage, never account identifiers."""
    if not verified_creator_id or author != verified_creator_id or memory.get(BINDING) != author:
        return None
    if memory.db.execute("SELECT 1 FROM opt_out WHERE author_id=?", (author,)).fetchone():
        return None
    try:
        started = float(memory.get(STARTED))
    except (TypeError, ValueError):
        return None
    count = memory.db.execute(
        "SELECT count(*) FROM reply_review r JOIN interactions i ON i.id=r.post_id "
        "WHERE i.author_id=? AND r.status='sent' AND r.published_id IS NOT NULL AND r.attempted>=?",
        (author, started)).fetchone()[0]
    return next(key for minimum, key, _ in reversed(STAGES) if count >= minimum)
