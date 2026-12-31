"""Private SQLite interaction queue. Never stores inbound post bodies or credentials."""
import os
import sqlite3
import time
from pathlib import Path

MAX_DAILY = 100
MAX_WINDOW = 5
WINDOW = 600
DAY = 86400
AUTO_DRAFT_WINDOW = 300
AUTO_DRAFT_LIMIT = 6


class InteractionMemory:
    def __init__(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Restrict new database files before SQLite opens them.
        fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(fd)
        os.chmod(path, 0o600)
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS opt_out(author_id TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS interactions(
                id TEXT PRIMARY KEY, author_id TEXT NOT NULL, state TEXT NOT NULL,
                created REAL NOT NULL, reserved REAL, selected TEXT);
            CREATE TABLE IF NOT EXISTS reads(
                receipt INTEGER PRIMARY KEY, at REAL NOT NULL, remaining INTEGER NOT NULL);
        """)

    def close(self):
        self.db.close()

    def get(self, key):
        row = self.db.execute("SELECT value FROM metadata WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def set(self, key, value):
        self.db.execute("INSERT OR REPLACE INTO metadata VALUES(?,?)", (key, str(value)))

    def ingest(self, rows, cursor, now=None):
        """Atomically save the entire bounded page batch and cursor."""
        now = time.time() if now is None else now
        self.db.execute("BEGIN IMMEDIATE")
        try:
            for post_id, author_id, action in rows:
                if action == "opt-out":
                    self.db.execute("INSERT OR IGNORE INTO opt_out VALUES(?)", (author_id,))
                    self.db.execute("UPDATE interactions SET state='ignored', selected=NULL WHERE author_id=?",
                                    (author_id,))
                blocked = self.db.execute("SELECT 1 FROM opt_out WHERE author_id=?", (author_id,)).fetchone()
                state = "queued" if action == "queue" and not blocked else "ignored"
                self.db.execute("INSERT OR IGNORE INTO interactions(id,author_id,state,created) VALUES(?,?,?,?)",
                                (post_id, author_id, state, now))
            # Never regress when two collectors race.
            prior = self.get("since_id")
            if cursor and (prior is None or int(cursor) > int(prior)):
                self.set("since_id", cursor)
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def queue(self):
        return self.db.execute("SELECT id FROM interactions WHERE state='queued' ORDER BY created,id").fetchall()

    def reserve(self, post_id, now=None, *, automatic=False):
        """Reserve once per interaction; automatic drafts have no daily quota."""
        now = time.time() if now is None else now
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute("SELECT state,author_id FROM interactions WHERE id=?", (post_id,)).fetchone()
            if not row or row[0] != "queued" or self.db.execute(
                "SELECT 1 FROM opt_out WHERE author_id=?", (row[1],)).fetchone():
                raise ValueError("Interaction is not eligible")
            daily, short = self.db.execute(
                "SELECT count(*), coalesce(sum(case when reserved>? then 1 else 0 end),0) "
                "FROM interactions WHERE reserved>?", (now-WINDOW, now-DAY)).fetchone()
            if automatic:
                recent = self.db.execute("SELECT count(*) FROM interactions WHERE reserved>?",
                                         (now-AUTO_DRAFT_WINDOW,)).fetchone()[0]
                capped = recent >= AUTO_DRAFT_LIMIT
            else:
                capped = daily >= MAX_DAILY or short >= MAX_WINDOW
            if capped:
                raise ValueError("Review rate limit reached")
            self.db.execute("UPDATE interactions SET state='reserved', reserved=? WHERE id=?", (now, post_id))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def finish(self, post_id, selected):
        # An opt-out may have arrived while the model was running.
        c = self.db.execute("UPDATE interactions SET state=?,selected=? WHERE id=? AND state='reserved'",
                            ("drafted" if selected else "rejected", selected or None, post_id))
        if c.rowcount != 1:
            raise ValueError("Review reservation is no longer active")

    def reserve_read(self, maximum, daily_limit, now=None):
        """Worst-case read-resource reservation; failed requests remain charged in estimate."""
        now = time.time() if now is None else now
        self.db.execute("BEGIN IMMEDIATE")
        try:
            charged = self.db.execute("SELECT coalesce(sum(remaining),0) FROM reads WHERE at>?",
                                      (now-DAY,)).fetchone()[0]
            if charged + maximum > daily_limit:
                raise ValueError("Estimated daily read limit reached")
            c = self.db.execute("INSERT INTO reads(at,remaining) VALUES(?,?)", (now, maximum))
            self.db.commit()
            return c.lastrowid
        except BaseException:
            self.db.rollback()
            raise

    def reconcile_read(self, receipt, actual):
        self.db.execute("UPDATE reads SET remaining=? WHERE receipt=? AND remaining>=?",
                        (actual, receipt, actual))
