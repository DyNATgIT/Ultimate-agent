"""
Memory Manager - 3-Layer Memory System

Layer 1: Session Memory (in-memory)
Layer 2: Persistent Memory (SQLite)
Layer 3: Semantic Memory (embeddings)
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
    memory_type: str  # "session", "persistent", "skill"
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
                id=row[0],
                content=row[1],
                memory_type=row[2],
                timestamp=row[3],
                metadata=json.loads(row[4]) if row[4] else {},
                importance=row[5]
            ))
        
        conn.close()
        return results
    
    def get_recent(self, limit: int = 10) -> List[Memory]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, content, memory_type, timestamp, metadata, importance
            FROM memories
            ORDER BY timestamp DESC
            LIMIT ?
        """, (limit,))
        
        results = []
        for row in cursor.fetchall():
            results.append(Memory(
                id=row[0],
                content=row[1],
                memory_type=row[2],
                timestamp=row[3],
                metadata=json.loads(row[4]) if row[4] else {},
                importance=row[5]
            ))
        
        conn.close()
        return results
    
    def set_preference(self, key: str, value: str):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO user_preferences (key, value, updated_at)
            VALUES (?, ?, ?)
        """, (key, value, time.time()))
        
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


class MemoryManager:
    """
    3-Layer Memory System
    
    Layer 1: Session Memory (in-memory, fast)
    Layer 2: Persistent Memory (SQLite, survives restart)
    Layer 3: Semantic Memory (embeddings, similarity search)
    """
    
    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.workspace.mkdir(parents=True, exist_ok=True)
        
        # Layer 1: Session
        self.session = SessionMemory()
        
        # Layer 2: Persistent
        db_path = self.workspace / "memory.db"
        self.persistent = PersistentMemory(str(db_path))
    
    def remember(self, content: str, memory_type: str = "session", importance: float = 0.5, metadata: Dict = None):
        """Store a memory"""
        # Always add to session
        self.session.add(content, memory_type, metadata)
        
        # Add important memories to persistent storage
        if importance >= 0.7 or memory_type == "persistent":
            self.persistent.save(content, memory_type, importance, metadata)
    
    def recall(self, query: str, limit: int = 5) -> List[Memory]:
        """Search for relevant memories"""
        results = []
        
        # Search session memory
        session_results = self.session.search(query, limit)
        results.extend(session_results)
        
        # Search persistent memory
        persistent_results = self.persistent.search(query, limit)
        results.extend(persistent_results)
        
        # Deduplicate and limit
        seen = set()
        unique_results = []
        for mem in results:
            if mem.id not in seen:
                seen.add(mem.id)
                unique_results.append(mem)
                if len(unique_results) >= limit:
                    break
        
        return unique_results
    
    def get_context(self, message: str) -> str:
        """Get relevant context for a message"""
        memories = self.recall(message, limit=3)
        
        if not memories:
            return ""
        
        context = "Relevant memories:\n"
        for mem in memories:
            context += f"- {mem.content[:200]}\n"
        
        return context
    
    def set_preference(self, key: str, value: str):
        """Set a user preference"""
        self.persistent.set_preference(key, value)
    
    def get_preferences(self) -> Dict[str, str]:
        """Get all user preferences"""
        return self.persistent.get_all_preferences()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics"""
        return {
            "session_memories": len(self.session.memories),
            "persistent_memories": len(self.persistent.get_recent(1000)),
            "preferences": len(self.persistent.get_all_preferences())
        }
    
    def clear_session(self):
        """Clear session memory"""
        self.session.clear()
    
    def clear_all(self):
        """Clear all memory"""
        self.session.clear()
        self.persistent.clear()
