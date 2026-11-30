import json
import sqlite3
import time
from pathlib import Path
from typing import Optional

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "osint_cache.db"


class LookupCache:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH, ttl_seconds: int = 86400):
        self.db_path = db_path
        self.ttl_seconds = ttl_seconds
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS lookup_cache (
                    target_e164 TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    cached_at REAL NOT NULL
                )
                """
            )

    def get(self, target_e164: str) -> Optional[dict]:
        now = time.time()
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT payload_json, cached_at FROM lookup_cache WHERE target_e164 = ?",
                (target_e164,),
            ).fetchone()

            if not row:
                return None

            payload_json, cached_at = row
            if (now - cached_at) > self.ttl_seconds:
                conn.execute(
                    "DELETE FROM lookup_cache WHERE target_e164 = ?",
                    (target_e164,),
                )
                return None

            return json.loads(payload_json)

    def set(self, target_e164: str, payload: dict) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO lookup_cache (target_e164, payload_json, cached_at)
                VALUES (?, ?, ?)
                """,
                (target_e164, json.dumps(payload), time.time()),
            )