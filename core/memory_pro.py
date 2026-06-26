"""
Professional Memory System - Inspired by Mem0, Letta, and Hermes Agent

Three layers:
1. Working Memory (context window) - Current conversation
2. Episodic Memory (SQLite) - Past interactions
3. Semantic Memory (Chroma vectors) - Knowledge graph
"""
import json
import time
import hashlib
import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class Memory:
    """A single memory"""
    id: str
    content: str
    memory_type: str  # working, episodic, semantic
    timestamp: float
    importance: float = 0.5
    access_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: List[float] = field(default_factory=list)


class ProfessionalMemoryManager:
    """
    Professional memory system inspired by:
    - Mem0: Auto-extraction of facts
    - Letta: OS-like memory tiers
    - Hermes Agent: Self-improving memory
    - Zep: Temporal knowledge graphs
    
    Features:
    - Automatic fact extraction
    - Semantic search via embeddings
    - Importance scoring
    - Cross-session learning
    """
    
    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.workspace.mkdir(parents=True, exist_ok=True)
        
        # Database paths
        self.db_path = self.workspace / "memory.db"
        self.embeddings_path = self.workspace / "embeddings.json"
        
        # In-memory cache
        self.working_memory: List[Memory] = []
        self.max_working = 50
        
        # Embeddings model (lazy load)
        self._embedder = None
        self._chroma = None
        
        # Initialize
        self._init_db()
        self._init_embeddings()
    
    def _init_db(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        # Episodic memory table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS episodic_memory (
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                timestamp REAL NOT NULL,
                importance REAL DEFAULT 0.5,
                access_count INTEGER DEFAULT 0,
                metadata TEXT,
                embedding BLOB
            )
        """)
        
        # Facts table (extracted knowledge)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS facts (
                id TEXT PRIMARY KEY,
                subject TEXT NOT NULL,
                predicate TEXT NOT NULL,
                object TEXT NOT NULL,
                confidence REAL DEFAULT 0.8,
                first_seen REAL,
                last_seen REAL,
                times_seen INTEGER DEFAULT 1,
                source TEXT
            )
        """)
        
        # User preferences
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at REAL
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_episodic_timestamp ON episodic_memory(timestamp)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_facts_subject ON facts(subject)")
        
        conn.commit()
        conn.close()
    
    def _init_embeddings(self):
        """Initialize embedding model"""
        try:
            from sentence_transformers import SentenceTransformer
            self._embedder = SentenceTransformer('all-MiniLM-L6-v2')
            print("✅ Embeddings model loaded")
        except ImportError:
            print("⚠️ sentence-transformers not installed. Install: pip install sentence-transformers")
        except Exception as e:
            print(f"⚠️ Embeddings error: {e}")
    
    async def remember(self, content: str, importance: float = 0.5, metadata: Dict = None):
        """
        Store a memory
        
        This automatically:
        1. Adds to working memory
        2. Saves to episodic memory
        3. Extracts and stores facts
        4. Generates embeddings
        """
        memory_id = hashlib.md5(f"{content}{time.time()}".encode()).hexdigest()[:12]
        
        # Generate embedding
        embedding = []
        if self._embedder:
            try:
                embedding = self._embedder.encode(content).tolist()
            except:
                pass
        
        # Create memory
        memory = Memory(
            id=memory_id,
            content=content,
            memory_type="episodic",
            timestamp=time.time(),
            importance=importance,
            metadata=metadata or {},
            embedding=embedding
        )
        
        # Add to working memory
        self.working_memory.append(memory)
        if len(self.working_memory) > self.max_working:
            self.working_memory.pop(0)
        
        # Save to episodic memory
        self._save_episodic(memory)
        
        # Extract facts
        await self._extract_facts(content)
        
        return memory
    
    def _save_episodic(self, memory: Memory):
        """Save memory to SQLite"""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO episodic_memory 
            (id, content, timestamp, importance, access_count, metadata, embedding)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            memory.id,
            memory.content,
            memory.timestamp,
            memory.importance,
            memory.access_count,
            json.dumps(memory.metadata),
            json.dumps(memory.embedding) if memory.embedding else None
        ))
        
        conn.commit()
        conn.close()
    
    async def _extract_facts(self, content: str):
        """Extract facts from content (simplified)"""
        # Simple fact extraction
        # In production, use an LLM to extract structured facts
        
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Look for patterns like "X is Y" or "X = Y"
            if ' is ' in line:
                parts = line.split(' is ', 1)
                if len(parts) == 2:
                    subject = parts[0].strip()
                    obj = parts[1].strip()
                    await self._save_fact(subject, "is", obj)
    
    async def _save_fact(self, subject: str, predicate: str, obj: str):
        """Save a fact to the knowledge graph"""
        fact_id = hashlib.md5(f"{subject}{predicate}{obj}".encode()).hexdigest()[:12]
        
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        # Check if fact exists
        cursor.execute("SELECT id, times_seen FROM facts WHERE subject=? AND predicate=? AND object=?", 
                      (subject, predicate, obj))
        existing = cursor.fetchone()
        
        if existing:
            # Update existing fact
            cursor.execute("""
                UPDATE facts SET last_seen=?, times_seen=times_seen+1 
                WHERE id=?
            """, (time.time(), existing[0]))
        else:
            # Insert new fact
            cursor.execute("""
                INSERT INTO facts (id, subject, predicate, object, first_seen, last_seen)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (fact_id, subject, predicate, obj, time.time(), time.time()))
        
        conn.commit()
        conn.close()
    
    async def recall(self, query: str, limit: int = 5) -> List[Memory]:
        """
        Recall relevant memories
        
        Uses:
        1. Semantic search (embeddings)
        2. Keyword search (fallback)
        3. Importance weighting
        """
        results = []
        
        # Search working memory
        for mem in reversed(self.working_memory):
            if query.lower() in mem.content.lower():
                results.append(mem)
                if len(results) >= limit:
                    return results
        
        # Search episodic memory with embeddings
        if self._embedder and self.working_memory and self.working_memory[0].embedding:
            query_embedding = self._embedder.encode(query).tolist()
            
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute("SELECT id, content, timestamp, importance, metadata, embedding FROM episodic_memory ORDER BY timestamp DESC LIMIT 100")
            
            scored = []
            for row in cursor.fetchall():
                if row[5]:  # Has embedding
                    try:
                        mem_embedding = json.loads(row[5])
                        similarity = self._cosine_similarity(query_embedding, mem_embedding)
                        scored.append((similarity, row))
                    except:
                        pass
            
            conn.close()
            
            # Sort by similarity
            scored.sort(key=lambda x: x[0], reverse=True)
            
            for sim, row in scored[:limit]:
                if sim > 0.3:  # Similarity threshold
                    results.append(Memory(
                        id=row[0],
                        content=row[1],
                        memory_type="episodic",
                        timestamp=row[2],
                        importance=row[3],
                        metadata=json.loads(row[4]) if row[4] else {}
                    ))
        
        # Fallback to keyword search
        if not results:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, content, timestamp, importance, metadata 
                FROM episodic_memory 
                WHERE content LIKE ? 
                ORDER BY importance DESC, timestamp DESC 
                LIMIT ?
            """, (f"%{query}%", limit))
            
            for row in cursor.fetchall():
                results.append(Memory(
                    id=row[0],
                    content=row[1],
                    memory_type="episodic",
                    timestamp=row[2],
                    importance=row[3],
                    metadata=json.loads(row[4]) if row[4] else {}
                ))
            
            conn.close()
        
        return results[:limit]
    
    async def get_facts(self, subject: str = None) -> List[Dict]:
        """Get facts from knowledge graph"""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        if subject:
            cursor.execute("SELECT * FROM facts WHERE subject LIKE ?", (f"%{subject}%",))
        else:
            cursor.execute("SELECT * FROM facts ORDER BY last_seen DESC LIMIT 50")
        
        results = []
        for row in cursor.fetchall():
            results.append({
                "id": row[0],
                "subject": row[1],
                "predicate": row[2],
                "object": row[3],
                "confidence": row[4],
                "times_seen": row[7]
            })
        
        conn.close()
        return results
    
    async def set_preference(self, key: str, value: str):
        """Set a user preference"""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO preferences (key, value, updated_at)
            VALUES (?, ?, ?)
        """, (key, value, time.time()))
        
        conn.commit()
        conn.close()
    
    async def get_preferences(self) -> Dict[str, str]:
        """Get all user preferences"""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM preferences")
        
        prefs = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()
        return prefs
    
    def get_context(self, query: str) -> str:
        """Get relevant context for a query"""
        # This is called synchronously, so we use simple search
        results = []
        
        # Search working memory
        for mem in reversed(self.working_memory):
            if query.lower() in mem.content.lower():
                results.append(mem.content[:200])
                if len(results) >= 3:
                    break
        
        if results:
            return "Relevant context:\n" + "\n".join(f"- {r}" for r in results)
        return ""
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics"""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM episodic_memory")
        episodic_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM facts")
        facts_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM preferences")
        prefs_count = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            "working_memory": len(self.working_memory),
            "episodic_memory": episodic_count,
            "facts": facts_count,
            "preferences": prefs_count,
            "embeddings_available": self._embedder is not None
        }
    
    def clear_session(self):
        """Clear working memory"""
        self.working_memory.clear()
    
    def clear_all(self):
        """Clear all memory"""
        self.working_memory.clear()
        
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()
        cursor.execute("DELETE FROM episodic_memory")
        cursor.execute("DELETE FROM facts")
        cursor.execute("DELETE FROM preferences")
        conn.commit()
        conn.close()
    
    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity"""
        dot_product = sum(x * y for x, y in zip(a, b))
        norm_a = sum(x ** 2 for x in a) ** 0.5
        norm_b = sum(x ** 2 for x in b) ** 0.5
        
        if norm_a == 0 or norm_b == 0:
            return 0
        
        return dot_product / (norm_a * norm_b)
