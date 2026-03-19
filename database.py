"""
database.py – SQLite persistence layer for the AI News Monitor.
Handles deduplication, snapshots, and alert tracking.
"""

import sqlite3
import hashlib
from datetime import datetime
from typing import Optional
from config import DB_PATH


class Database:
    """Thin wrapper around SQLite for the AI News Monitor."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or str(DB_PATH)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    # ── Schema ─────────────────────────────────────────────────────────────

    def _create_tables(self):
        c = self.conn.cursor()

        c.execute("""
            CREATE TABLE IF NOT EXISTS blog_posts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                source      TEXT    NOT NULL,
                url         TEXT    NOT NULL UNIQUE,
                title       TEXT    NOT NULL,
                summary     TEXT,
                body_text   TEXT,
                published   TEXT,
                detected_at TEXT    NOT NULL DEFAULT (datetime('now'))
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS arena_snapshots (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                model_name   TEXT    NOT NULL,
                elo          REAL,
                rank         INTEGER,
                ci_lower     REAL,
                ci_upper     REAL,
                votes        INTEGER,
                snapshot_at  TEXT    NOT NULL DEFAULT (datetime('now'))
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS aa_snapshots (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                model_name          TEXT    NOT NULL,
                model_id            TEXT,
                intelligence_index  REAL,
                tokens_per_sec      REAL,
                price_input         REAL,
                price_output        REAL,
                context_window      INTEGER,
                api_available       INTEGER DEFAULT 1,
                provider            TEXT,
                snapshot_at         TEXT    NOT NULL DEFAULT (datetime('now'))
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS reddit_posts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id     TEXT    NOT NULL UNIQUE,
                subreddit   TEXT    NOT NULL,
                title       TEXT    NOT NULL,
                score       INTEGER,
                num_comments INTEGER,
                url         TEXT,
                keyword     TEXT,
                detected_at TEXT    NOT NULL DEFAULT (datetime('now'))
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS alerts_sent (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_hash TEXT    NOT NULL UNIQUE,
                alert_type TEXT,
                details    TEXT,
                sent_at    TEXT    NOT NULL DEFAULT (datetime('now'))
            )
        """)

        # Per-model benchmark scores over time (for trend tracking)
        c.execute("""
            CREATE TABLE IF NOT EXISTS benchmark_history (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                model_name          TEXT    NOT NULL,
                model_id            TEXT,
                source              TEXT    NOT NULL DEFAULT 'aa',
                intelligence_index  REAL,
                coding_index        REAL,
                math_index          REAL,
                reasoning_index     REAL,
                knowledge_index     REAL,
                instruction_index   REAL,
                creative_index      REAL,
                tokens_per_sec      REAL,
                price_input         REAL,
                price_output        REAL,
                elo                 REAL,
                arena_rank          INTEGER,
                snapshot_at         TEXT    NOT NULL DEFAULT (datetime('now'))
            )
        """)

        # Indices for fast lookups
        c.execute("""
            CREATE INDEX IF NOT EXISTS idx_bh_model
            ON benchmark_history (model_name, snapshot_at DESC)
        """)

        self.conn.commit()

    # ── Blog Posts ─────────────────────────────────────────────────────────

    def insert_blog_post(self, source: str, url: str, title: str,
                         summary: str = "", body_text: str = "",
                         published: str = "") -> bool:
        """Insert a blog post. Returns True if new (not duplicate)."""
        try:
            self.conn.execute(
                """INSERT INTO blog_posts (source, url, title, summary, body_text, published)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (source, url, title, summary, body_text, published),
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_recent_blog_posts(self, limit: int = 10, source: str | None = None):
        """Get recent blog posts, optionally filtered by source."""
        if source:
            rows = self.conn.execute(
                "SELECT * FROM blog_posts WHERE source = ? ORDER BY detected_at DESC LIMIT ?",
                (source, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM blog_posts ORDER BY detected_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    # ── Arena Snapshots ────────────────────────────────────────────────────

    def insert_arena_snapshot(self, models: list[dict]):
        """Insert a batch of arena model snapshots."""
        now = datetime.utcnow().isoformat()
        for m in models:
            self.conn.execute(
                """INSERT INTO arena_snapshots
                   (model_name, elo, rank, ci_lower, ci_upper, votes, snapshot_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (m["model_name"], m.get("elo"), m.get("rank"),
                 m.get("ci_lower"), m.get("ci_upper"), m.get("votes"), now),
            )
        self.conn.commit()

    def get_latest_arena_snapshot(self) -> list[dict]:
        """Get the most recent arena snapshot (all models from the latest batch)."""
        row = self.conn.execute(
            "SELECT snapshot_at FROM arena_snapshots ORDER BY snapshot_at DESC LIMIT 1"
        ).fetchone()
        if not row:
            return []
        rows = self.conn.execute(
            "SELECT * FROM arena_snapshots WHERE snapshot_at = ? ORDER BY rank ASC",
            (row["snapshot_at"],),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_previous_arena_snapshot(self) -> list[dict]:
        """Get the second-most-recent arena snapshot."""
        snapshots = self.conn.execute(
            "SELECT DISTINCT snapshot_at FROM arena_snapshots ORDER BY snapshot_at DESC LIMIT 2"
        ).fetchall()
        if len(snapshots) < 2:
            return []
        rows = self.conn.execute(
            "SELECT * FROM arena_snapshots WHERE snapshot_at = ? ORDER BY rank ASC",
            (snapshots[1]["snapshot_at"],),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_arena_history(self, model_name: str, limit: int = 20) -> list[dict]:
        """Get Elo history for a specific model."""
        rows = self.conn.execute(
            """SELECT elo, rank, snapshot_at FROM arena_snapshots
               WHERE model_name = ? ORDER BY snapshot_at DESC LIMIT ?""",
            (model_name, limit),
        ).fetchall()
        return [dict(r) for r in rows]

    # ── Artificial Analysis Snapshots ──────────────────────────────────────

    def insert_aa_snapshot(self, models: list[dict]):
        """Insert a batch of Artificial Analysis model snapshots."""
        now = datetime.utcnow().isoformat()
        for m in models:
            self.conn.execute(
                """INSERT INTO aa_snapshots
                   (model_name, model_id, intelligence_index, tokens_per_sec,
                    price_input, price_output, context_window, api_available,
                    provider, snapshot_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (m.get("model_name"), m.get("model_id"),
                 m.get("intelligence_index"), m.get("tokens_per_sec"),
                 m.get("price_input"), m.get("price_output"),
                 m.get("context_window"), m.get("api_available", 1),
                 m.get("provider"), now),
            )
        self.conn.commit()

    def get_latest_aa_snapshot(self) -> list[dict]:
        """Get the most recent AA snapshot."""
        row = self.conn.execute(
            "SELECT snapshot_at FROM aa_snapshots ORDER BY snapshot_at DESC LIMIT 1"
        ).fetchone()
        if not row:
            return []
        rows = self.conn.execute(
            "SELECT * FROM aa_snapshots WHERE snapshot_at = ? ORDER BY intelligence_index DESC",
            (row["snapshot_at"],),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_aa_model(self, model_name: str) -> Optional[dict]:
        """Get the latest AA data for a specific model (fuzzy match)."""
        row = self.conn.execute(
            """SELECT * FROM aa_snapshots
               WHERE LOWER(model_name) LIKE ?
               ORDER BY snapshot_at DESC LIMIT 1""",
            (f"%{model_name.lower()}%",),
        ).fetchone()
        return dict(row) if row else None

    def get_aa_history(self, model_name: str, limit: int = 20) -> list[dict]:
        """Get price/speed history for a model."""
        rows = self.conn.execute(
            """SELECT tokens_per_sec, price_input, price_output, snapshot_at
               FROM aa_snapshots WHERE LOWER(model_name) LIKE ?
               ORDER BY snapshot_at DESC LIMIT ?""",
            (f"%{model_name.lower()}%", limit),
        ).fetchall()
        return [dict(r) for r in rows]

    # ── Reddit Posts ───────────────────────────────────────────────────────

    def insert_reddit_post(self, post_id: str, subreddit: str, title: str,
                           score: int, num_comments: int, url: str,
                           keyword: str) -> bool:
        try:
            self.conn.execute(
                """INSERT INTO reddit_posts
                   (post_id, subreddit, title, score, num_comments, url, keyword)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (post_id, subreddit, title, score, num_comments, url, keyword),
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_recent_reddit(self, limit: int = 10, keyword: str | None = None):
        if keyword:
            rows = self.conn.execute(
                """SELECT * FROM reddit_posts WHERE keyword = ?
                   ORDER BY score DESC LIMIT ?""",
                (keyword, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM reddit_posts ORDER BY detected_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    # ── Alert Deduplication ────────────────────────────────────────────────

    def is_alert_sent(self, alert_type: str, details: str) -> bool:
        """Check if we already sent this exact alert."""
        h = hashlib.sha256(f"{alert_type}:{details}".encode()).hexdigest()
        row = self.conn.execute(
            "SELECT 1 FROM alerts_sent WHERE alert_hash = ?", (h,)
        ).fetchone()
        return row is not None

    def mark_alert_sent(self, alert_type: str, details: str):
        h = hashlib.sha256(f"{alert_type}:{details}".encode()).hexdigest()
        try:
            self.conn.execute(
                "INSERT INTO alerts_sent (alert_hash, alert_type, details) VALUES (?, ?, ?)",
                (h, alert_type, details),
            )
            self.conn.commit()
        except sqlite3.IntegrityError:
            pass

    # ── Benchmark History Tracking ──────────────────────────────────────────

    def insert_benchmark_snapshot(self, models: list[dict],
                                  arena_models: list[dict] | None = None):
        """
        Store a combined benchmark snapshot for trend tracking.
        Merges AA data with Arena data per model.
        """
        now = datetime.utcnow().isoformat()
        arena_map = {}
        if arena_models:
            arena_map = {m["model_name"].lower(): m for m in arena_models}

        for m in models:
            name = m.get("model_name", "")
            arena = arena_map.get(name.lower(), {})
            benchmarks = m.get("benchmarks", {})

            self.conn.execute(
                """INSERT INTO benchmark_history
                   (model_name, model_id, source, intelligence_index,
                    coding_index, math_index, reasoning_index,
                    knowledge_index, instruction_index, creative_index,
                    tokens_per_sec, price_input, price_output,
                    elo, arena_rank, snapshot_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (name, m.get("model_id"), "aa",
                 m.get("intelligence_index"),
                 benchmarks.get("coding_index"),
                 benchmarks.get("math_index"),
                 benchmarks.get("reasoning_index"),
                 benchmarks.get("knowledge_index"),
                 benchmarks.get("instruction_following_index"),
                 benchmarks.get("creative_writing_index"),
                 m.get("tokens_per_sec"),
                 m.get("price_input"),
                 m.get("price_output"),
                 arena.get("elo"),
                 arena.get("rank"),
                 now),
            )
        self.conn.commit()

    def get_benchmark_deltas(self, model_name: str,
                              days_ago: int = 7) -> dict:
        """
        Compare latest benchmark values to values from `days_ago` days back.
        Returns dict with field -> (current, old, delta) tuples.
        Pure SQL — no LLM needed.
        """
        fields = [
            "intelligence_index", "coding_index", "math_index",
            "reasoning_index", "knowledge_index", "instruction_index",
            "creative_index", "tokens_per_sec", "price_input",
            "price_output", "elo", "arena_rank",
        ]

        # Latest values
        latest = self.conn.execute(
            """SELECT * FROM benchmark_history
               WHERE LOWER(model_name) LIKE ?
               ORDER BY snapshot_at DESC LIMIT 1""",
            (f"%{model_name.lower()}%",),
        ).fetchone()

        if not latest:
            return {}

        # Values from N days ago
        old = self.conn.execute(
            """SELECT * FROM benchmark_history
               WHERE LOWER(model_name) LIKE ?
                 AND snapshot_at <= datetime('now', ?)
               ORDER BY snapshot_at DESC LIMIT 1""",
            (f"%{model_name.lower()}%", f"-{days_ago} days"),
        ).fetchone()

        result = {}
        latest_d = dict(latest)
        old_d = dict(old) if old else {}

        for f in fields:
            cur = latest_d.get(f)
            prev = old_d.get(f)
            if cur is not None:
                delta = round(cur - prev, 2) if prev is not None else None
                result[f] = {"current": cur, "previous": prev, "delta": delta}

        return result

    def get_benchmark_timeline(self, model_name: str,
                                limit: int = 30) -> list[dict]:
        """Get the full benchmark history for a model (for charts)."""
        rows = self.conn.execute(
            """SELECT * FROM benchmark_history
               WHERE LOWER(model_name) LIKE ?
               ORDER BY snapshot_at DESC LIMIT ?""",
            (f"%{model_name.lower()}%", limit),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_all_model_deltas(self, days_ago: int = 7) -> list[dict]:
        """
        Get deltas for all models at once — used for overview tables.
        Returns list of dicts with model_name + field deltas.
        """
        # Get unique model names from recent data
        names = self.conn.execute(
            """SELECT DISTINCT model_name FROM benchmark_history
               WHERE snapshot_at >= datetime('now', '-1 day')
               ORDER BY model_name"""
        ).fetchall()

        results = []
        for row in names:
            deltas = self.get_benchmark_deltas(row["model_name"], days_ago)
            if deltas:
                deltas["model_name"] = row["model_name"]
                results.append(deltas)
        return results

    # ── Utility ────────────────────────────────────────────────────────────

    def close(self):
        self.conn.close()
