"""In-process memory store (SQLite-backed for persistence, swappable to Tair/RDS)."""
from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path
from typing import Optional
from .models import EpisodicMemory, SemanticMemory, MemoryStatus, MemoryTier


DB_PATH = Path("mnemosyne.db")


def _get_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    conn = _get_conn(db_path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS episodic (
            memory_id TEXT PRIMARY KEY,
            session_id TEXT,
            content TEXT NOT NULL,
            tier TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at REAL,
            last_accessed REAL,
            access_count INTEGER DEFAULT 0,
            salience REAL DEFAULT 0.5,
            retention REAL DEFAULT 1.0,
            embedding TEXT,
            metadata TEXT
        );
        CREATE TABLE IF NOT EXISTS semantic (
            memory_id TEXT PRIMARY KEY,
            content TEXT NOT NULL,
            source_ids TEXT,
            created_at REAL,
            last_accessed REAL,
            access_count INTEGER DEFAULT 0,
            confidence REAL DEFAULT 1.0,
            category TEXT DEFAULT 'fact',
            superseded_by TEXT,
            embedding TEXT
        );
    """)
    conn.commit()
    conn.close()


class MemoryStore:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        init_db(db_path)

    def _conn(self) -> sqlite3.Connection:
        return _get_conn(self.db_path)

    # ── Episodic ─────────────────────────────────────────────────────────────

    def save_episodic(self, m: EpisodicMemory) -> None:
        with self._conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO episodic
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                m.memory_id, m.session_id, m.content,
                m.tier.value, m.status.value,
                m.created_at, m.last_accessed, m.access_count,
                m.salience, m.retention,
                json.dumps(m.embedding),
                json.dumps(m.metadata),
            ))

    def load_episodic(
        self,
        session_id: Optional[str] = None,
        status_filter: Optional[list[str]] = None,
        limit: int = 500,
    ) -> list[EpisodicMemory]:
        sql = "SELECT * FROM episodic WHERE 1=1"
        params: list = []
        if session_id:
            sql += " AND session_id = ?"
            params.append(session_id)
        if status_filter:
            placeholders = ",".join("?" * len(status_filter))
            sql += f" AND status IN ({placeholders})"
            params.extend(status_filter)
        sql += " ORDER BY last_accessed DESC LIMIT ?"
        params.append(limit)

        with self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()

        result = []
        for r in rows:
            m = EpisodicMemory(content=r["content"])
            m.memory_id = r["memory_id"]
            m.session_id = r["session_id"] or ""
            m.tier = MemoryTier(r["tier"])
            m.status = MemoryStatus(r["status"])
            m.created_at = r["created_at"]
            m.last_accessed = r["last_accessed"]
            m.access_count = r["access_count"]
            m.salience = r["salience"]
            m.retention = r["retention"]
            m.embedding = json.loads(r["embedding"] or "[]")
            m.metadata = json.loads(r["metadata"] or "{}")
            result.append(m)
        return result

    def update_episodic_batch(self, memories: list[EpisodicMemory]) -> None:
        with self._conn() as conn:
            conn.executemany("""
                UPDATE episodic SET status=?, retention=?, last_accessed=?, access_count=?
                WHERE memory_id=?
            """, [
                (m.status.value, m.retention, m.last_accessed, m.access_count, m.memory_id)
                for m in memories
            ])

    def count_episodic(self, status: Optional[str] = None) -> int:
        sql = "SELECT COUNT(*) FROM episodic"
        params: list = []
        if status:
            sql += " WHERE status=?"
            params.append(status)
        with self._conn() as conn:
            return conn.execute(sql, params).fetchone()[0]

    # ── Semantic ──────────────────────────────────────────────────────────────

    def save_semantic(self, m: SemanticMemory) -> None:
        with self._conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO semantic
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (
                m.memory_id, m.content,
                json.dumps(m.source_ids),
                m.created_at, m.last_accessed, m.access_count,
                m.confidence, m.category,
                m.superseded_by,
                json.dumps(m.embedding),
            ))

    def load_semantic(
        self,
        active_only: bool = True,
        limit: int = 200,
    ) -> list[SemanticMemory]:
        sql = "SELECT * FROM semantic"
        params: list = []
        if active_only:
            sql += " WHERE superseded_by IS NULL"
        sql += " ORDER BY last_accessed DESC LIMIT ?"
        params.append(limit)

        with self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()

        result = []
        for r in rows:
            m = SemanticMemory(content=r["content"])
            m.memory_id = r["memory_id"]
            m.source_ids = json.loads(r["source_ids"] or "[]")
            m.created_at = r["created_at"]
            m.last_accessed = r["last_accessed"]
            m.access_count = r["access_count"]
            m.confidence = r["confidence"]
            m.category = r["category"]
            m.superseded_by = r["superseded_by"]
            m.embedding = json.loads(r["embedding"] or "[]")
            result.append(m)
        return result

    def count_semantic(self) -> int:
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) FROM semantic WHERE superseded_by IS NULL").fetchone()[0]
