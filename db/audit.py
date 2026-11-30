import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "osint_cache.db"


def redact_number(e164: str) -> str:
    """Mask middle digits for privacy-compliant audit logging."""
    if len(e164) <= 6:
        return "***"
    return f"{e164[:3]}{'*' * (len(e164) - 7)}{e164[-4:]}"


class AuditLogger:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_utc TEXT NOT NULL,
                    redacted_target TEXT NOT NULL,
                    risk_score INTEGER NOT NULL,
                    risk_level TEXT NOT NULL,
                    purpose TEXT NOT NULL,
                    cache_hit INTEGER NOT NULL
                )
                """
            )

    def log_query(
        self,
        target_e164: str,
        risk_score: int,
        risk_level: str,
        purpose: str = "Authorized OSINT triage",
        cache_hit: bool = False,
    ) -> None:
        now_utc = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO audit_log (
                    timestamp_utc, redacted_target, risk_score, risk_level, purpose, cache_hit
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (now_utc, redact_number(target_e164), risk_score, risk_level, purpose, int(cache_hit)),
            )

    def recent_logs(self, limit: int = 10) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]
