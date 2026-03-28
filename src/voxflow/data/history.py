import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from gi.repository import GLib

@dataclass
class TranscriptionEntry:
    id: int
    timestamp: datetime
    content: str

class HistoryManager:
    """Gestor de historial de transcripciones utilizando SQLite."""

    def __init__(self, db_path: Path | None = None):
        if db_path is None:
            # Usar la carpeta de datos de usuario estándar en Linux
            app_data_dir = Path(GLib.get_user_data_dir()) / "voxflow"
            app_data_dir.mkdir(parents=True, exist_ok=True)
            self._db_path = app_data_dir / "history.db"
        else:
            self._db_path = db_path

        self._conn = None
        self._init_db()

    def _init_db(self) -> None:
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS transcriptions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    content TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_timestamp ON transcriptions(timestamp DESC)"
            )

    def add_entry(self, content: str) -> TranscriptionEntry:
        now = datetime.now()
        iso_timestamp = now.isoformat()
        with self._conn:
            cursor = self._conn.execute(
                "INSERT INTO transcriptions (timestamp, content) VALUES (?, ?)",
                (iso_timestamp, content)
            )
            entry_id = cursor.lastrowid
            return TranscriptionEntry(
                id=entry_id, 
                timestamp=now, 
                content=content
            )
            
    def get_recent_entries(self, limit: int = 20) -> list[TranscriptionEntry]:
        cursor = self._conn.execute(
            "SELECT id, timestamp, content FROM transcriptions ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        )
        result = []
        for row in cursor.fetchall():
            ts = datetime.fromisoformat(row["timestamp"])
            result.append(
                TranscriptionEntry(id=row["id"], timestamp=ts, content=row["content"])
            )
        return result

    def delete_entry(self, entry_id: int) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM transcriptions WHERE id = ?", (entry_id,))
            
    def close(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None
