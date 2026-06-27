"""
Memory Manager - 3-Layer Memory System with Project Context

Layer 1: Session Memory (in-memory)
Layer 2: Persistent Memory (SQLite)
Layer 3: Project Context (decisions, architecture, project state)
"""
import sqlite3
import json
import time
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Memory:
    """A single memory entry"""
    id: str
    content: str
    memory_type: str
    timestamp: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    importance: float = 0.5


class SessionMemory:
    """In-memory session storage"""

    def __init__(self, max_size: int = 100):
        self.memories: List[Memory] = []
        self.max_size = max_size

    def add(self, content: str, memory_type: str = "session", metadata: Dict = None):
        memory = Memory(
            id=hashlib.md5(f"{content}{time.time()}".encode()).hexdigest()[:12],
            content=content,
            memory_type=memory_type,
            timestamp=time.time(),
            metadata=metadata or {}
        )
        self.memories.append(memory)
        if len(self.memories) > self.max_size:
            self.memories.pop(0)

    def search(self, query: str, limit: int = 5) -> List[Memory]:
        results = []
        for mem in reversed(self.memories):
            if query.lower() in mem.content.lower():
                results.append(mem)
                if len(results) >= limit:
                    break
        return results

    def get_recent(self, limit: int = 10) -> List[Memory]:
        return self.memories[-limit:]

    def clear(self):
        self.memories.clear()


class PersistentMemory:
    """SQLite-based persistent storage"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                memory_type TEXT NOT NULL,
                timestamp REAL NOT NULL,
                metadata TEXT,
                importance REAL DEFAULT 0.5
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_preferences (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at REAL
            )
        """)
        conn.commit()
        conn.close()

    def save(self, content: str, memory_type: str = "persistent", importance: float = 0.5, metadata: Dict = None):
        memory_id = hashlib.md5(f"{content}{time.time()}".encode()).hexdigest()[:12]
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO memories (id, content, memory_type, timestamp, metadata, importance)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (memory_id, content, memory_type, time.time(), json.dumps(metadata or {}), importance))
        conn.commit()
        conn.close()
        return memory_id

    def search(self, query: str, limit: int = 5) -> List[Memory]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, content, memory_type, timestamp, metadata, importance
            FROM memories
            WHERE content LIKE ?
            ORDER BY importance DESC, timestamp DESC
            LIMIT ?
        """, (f"%{query}%", limit))
        results = []
        for row in cursor.fetchall():
            results.append(Memory(
                id=row[0], content=row[1], memory_type=row[2],
                timestamp=row[3], metadata=json.loads(row[4]) if row[4] else {},
                importance=row[5]
            ))
        conn.close()
        return results

    def search_by_type(self, memory_type: str, limit: int = 20) -> List[Memory]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, content, memory_type, timestamp, metadata, importance
            FROM memories WHERE memory_type = ?
            ORDER BY timestamp DESC LIMIT ?
        """, (memory_type, limit))
        results = []
        for row in cursor.fetchall():
            results.append(Memory(
                id=row[0], content=row[1], memory_type=row[2],
                timestamp=row[3], metadata=json.loads(row[4]) if row[4] else {},
                importance=row[5]
            ))
        conn.close()
        return results

    def get_recent(self, limit: int = 10) -> List[Memory]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, content, memory_type, timestamp, metadata, importance
            FROM memories ORDER BY timestamp DESC LIMIT ?
        """, (limit,))
        results = []
        for row in cursor.fetchall():
            results.append(Memory(
                id=row[0], content=row[1], memory_type=row[2],
                timestamp=row[3], metadata=json.loads(row[4]) if row[4] else {},
                importance=row[5]
            ))
        conn.close()
        return results

    def set_preference(self, key: str, value: str):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT OR REPLACE INTO user_preferences (key, value, updated_at) VALUES (?, ?, ?)",
                       (key, value, time.time()))
        conn.commit()
        conn.close()

    def get_preference(self, key: str) -> Optional[str]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM user_preferences WHERE key = ?", (key,))
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else None

    def get_all_preferences(self) -> Dict[str, str]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM user_preferences")
        results = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()
        return results

    def clear(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM memories")
        cursor.execute("DELETE FROM user_preferences")
        conn.commit()
        conn.close()


class ProjectMemoryContext:
    """Tracks project-level decisions, architecture choices, and state."""

    def __init__(self, persistent: PersistentMemory):
        self.persistent = persistent
        self._decisions: list[dict] = []

    def set_project(self, project_name: str):
        self.persistent.set_preference("current_project", project_name)

    def get_current_project(self) -> Optional[str]:
        return self.persistent.get_preference("current_project")

    def record_decision(self, context: str, decision: str, rationale: str, project: str = ""):
        proj = project or self.get_current_project() or "general"
        entry = {
            "type": "decision",
            "project": proj,
            "context": context,
            "decision": decision,
            "rationale": rationale,
            "timestamp": datetime.now().isoformat(),
        }
        content = f"[Decision][{proj}] {decision}"
        self.persistent.save(content, memory_type="persistent", importance=0.8, metadata=entry)
        self._decisions.append(entry)

    def set_project_key(self, project: str, key: str, value: str):
        self.persistent.set_preference(f"project_{project}_{key}", value)

    def get_project_keys(self, project: str) -> dict:
        all_prefs = self.persistent.get_all_preferences()
        prefix = f"project_{project}_"
        return {k[len(prefix):]: v for k, v in all_prefs.items() if k.startswith(prefix)}

    def get_recent_decisions(self, project: str = "", limit: int = 10) -> list[dict]:
        memories = self.persistent.search("[Decision]", limit=50)
        results = []
        for mem in memories:
            if project and project not in mem.content:
                continue
            if isinstance(mem.metadata, dict) and "decision" in mem.metadata:
                results.append(mem.metadata)
        return results[:limit]

    def build_context(self, query: str = "") -> str:
        parts = []
        proj = self.get_current_project()
        if proj:
            ctx = self.get_project_keys(proj)
            if ctx:
                parts.append(f"Project ({proj}) context:")
                for k, v in ctx.items():
                    parts.append(f"  - {k}: {v}")
        decisions = self.get_recent_decisions(proj or "", limit=5)
        if decisions:
            parts.append("\nDecisions:")
            for d in decisions:
                parts.append(f"  - {d.get('decision', 'N/A')}")
        return "\n".join(parts)


class MemoryManager:
    """
    3-Layer Memory System with Project Context

    Layer 1: Session Memory (in-memory)
    Layer 2: Persistent Memory (SQLite)
    Layer 3: Project Context (decisions, architecture, state)
    """

    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.workspace.mkdir(parents=True, exist_ok=True)

        self.session = SessionMemory()
        db_path = self.workspace / "memory.db"
        self.persistent = PersistentMemory(str(db_path))
        self.project_memory = ProjectMemoryContext(self.persistent)

    def remember(self, content: str, memory_type: str = "session", importance: float = 0.5, metadata: Dict = None):
        self.session.add(content, memory_type, metadata)
        if importance >= 0.7 or memory_type == "persistent":
            self.persistent.save(content, memory_type, importance, metadata)

    def recall(self, query: str, limit: int = 5) -> List[Memory]:
        results = []
        session_results = self.session.search(query, limit)
        results.extend(session_results)
        persistent_results = self.persistent.search(query, limit)
        results.extend(persistent_results)
        seen = set()
        unique = []
        for mem in results:
            if mem.id not in seen:
                seen.add(mem.id)
                unique.append(mem)
                if len(unique) >= limit:
                    break
        return unique

    def get_context(self, message: str) -> str:
        parts = []
        memories = self.recall(message, limit=3)
        if memories:
            parts.append("Previous conversations:")
            for mem in memories:
                parts.append(f"  - {mem.content[:200]}")
        proj_ctx = self.project_memory.build_context(message)
        if proj_ctx:
            parts.append(proj_ctx)
        return "\n".join(parts)

    def set_preference(self, key: str, value: str):
        self.persistent.set_preference(key, value)

    def get_preferences(self) -> Dict[str, str]:
        return self.persistent.get_all_preferences()

    def get_stats(self) -> Dict[str, Any]:
        return {
            "session_memories": len(self.session.memories),
            "project_context": True,
        }

    def clear_session(self):
        self.session.clear()

    def clear_all(self):
        self.session.clear()
        self.persistent.clear()
