"""SQLite persistence for MindMate mood check-ins and anonymized safety audit counts."""

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import uuid

from .schemas import MoodEntryOut, MoodType


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DatabaseManager:
    """Lightweight SQLite data access layer using WAL mode."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def initialize(self) -> None:
        """Create tables and indexes if they do not exist."""
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS moods (
                    id TEXT PRIMARY KEY,
                    date TEXT NOT NULL UNIQUE,
                    mood TEXT NOT NULL,
                    note TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_moods_date ON moods(date);

                CREATE TABLE IF NOT EXISTS safety_events (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    safety_level TEXT NOT NULL,
                    category TEXT NOT NULL,
                    source TEXT NOT NULL,
                    language TEXT NOT NULL,
                    triggered_rules_json TEXT NOT NULL,
                    post_check_action TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_safety_events_level ON safety_events(safety_level);
                """
            )

    def check_connection(self) -> bool:
        """Verify database connectivity."""
        try:
            with self._connect() as conn:
                conn.execute("SELECT 1").fetchone()
            return True
        except sqlite3.Error:
            return False

    def upsert_mood(self, date: str, mood: MoodType, note: str) -> MoodEntryOut:
        """Insert or update the mood check-in for a given ISO date."""
        now = _utc_now_iso()
        entry_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO moods (id, date, mood, note, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(date) DO UPDATE SET
                    mood = excluded.mood,
                    note = excluded.note,
                    updated_at = excluded.updated_at
                """,
                (entry_id, date, mood, note, now, now),
            )
            row = conn.execute(
                "SELECT id, date, mood, note, created_at, updated_at FROM moods WHERE date = ?",
                (date,),
            ).fetchone()
        return MoodEntryOut(**dict(row))

    def list_moods(self, date_from: str, date_to: str) -> list[MoodEntryOut]:
        """Return mood check-ins within an inclusive [date_from, date_to] range."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, date, mood, note, created_at, updated_at
                FROM moods
                WHERE date >= ? AND date <= ?
                ORDER BY date ASC
                """,
                (date_from, date_to),
            ).fetchall()
        return [MoodEntryOut(**dict(row)) for row in rows]

    def delete_mood(self, entry_id: str) -> bool:
        """Delete a mood check-in by id."""
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM moods WHERE id = ?", (entry_id,))
        return cursor.rowcount > 0

    def log_safety_event(
        self,
        safety_level: str,
        category: str,
        source: str,
        language: str,
        triggered_rules: list[str],
        post_check_action: str | None = None,
    ) -> None:
        """Record anonymized guardrail telemetry (never stores user message text)."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO safety_events (
                    id, created_at, safety_level, category, source, language, triggered_rules_json, post_check_action
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    _utc_now_iso(),
                    safety_level,
                    category,
                    source,
                    language,
                    json.dumps(triggered_rules),
                    post_check_action,
                ),
            )

    def get_stats(self) -> dict[str, object]:
        """Aggregate anonymized guardrail and mood counts."""
        with self._connect() as conn:
            total_chat = conn.execute("SELECT COUNT(*) FROM safety_events").fetchone()[0]
            total_moods = conn.execute("SELECT COUNT(*) FROM moods").fetchone()[0]
            safety_rows = conn.execute(
                "SELECT safety_level, COUNT(*) AS cnt FROM safety_events GROUP BY safety_level"
            ).fetchall()
            source_rows = conn.execute(
                "SELECT source, COUNT(*) AS cnt FROM safety_events GROUP BY source"
            ).fetchall()
            category_rows = conn.execute(
                "SELECT category, COUNT(*) AS cnt FROM safety_events GROUP BY category"
            ).fetchall()

        return {
            "total_chat_requests": total_chat,
            "safety_breakdown": {row["safety_level"]: row["cnt"] for row in safety_rows},
            "source_breakdown": {row["source"]: row["cnt"] for row in source_rows},
            "category_breakdown": {row["category"]: row["cnt"] for row in category_rows},
            "total_mood_checkins": total_moods,
        }
