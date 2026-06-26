"""
Vector Memory - Semantic search using embeddings (Inspired by Chroma)

Features:
- Store memories as vectors
- Semantic search (find similar memories)
- Cross-session recall
"""
import json
import hashlib
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class VectorMemory:
    """A memory stored as a vector"""
    id: str
    content: str
    embedding: List[float] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = 0


class VectorMemoryManager:
    """
    Vector-based memory using Chroma or simple embeddings
    
    Features:
    - Semantic search
    - Similarity matching
    - Cross-session recall
    """
    
    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.db_path = self.workspace / "vector_memory.json"
        self.memories: List[VectorMemory] = []
        self.embeddings_available = False
        self._init_embeddings()
        self._load_memories()
    
    def _init_embeddings(self):
        """Initialize embedding model"""
        try:
            # Try to use sentence-transformers for embeddings
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
            self.embeddings_available = True
            print("✅ Vector embeddings loaded")
        except ImportError:
            print("⚠️ Sentence transformers not available. Install: pip install sentence-transformers")
        except Exception as e:
            print(f"⚠️ Embeddings error: {e}")
    
    def _load_memories(self):
        """Load memories from disk"""
        if self.db_path.exists():
            try:
                data = json.loads(self.db_path.read_text())
                self.memories = [VectorMemory(**m) for m in data]
            except:
                pass
    
    def _save_memories(self):
        """Save memories to disk"""
        self.workspace.mkdir(parents=True, exist_ok=True)
        data = [
            {
                "id": m.id,
                "content": m.content,
                "embedding": m.embedding,
                "metadata": m.metadata,
                "timestamp": m.timestamp
            }
            for m in self.memories
        ]
        self.db_path.write_text(json.dumps(data, indent=2))
    
    async def add(self, content: str, metadata: Dict = None) -> VectorMemory:
        """Add a memory with vector embedding"""
        memory_id = hashlib.md5(f"{content}{time.time()}".encode()).hexdigest()[:12]
        
        # Generate embedding
        embedding = []
        if self.embeddings_available:
            try:
                embedding = self.model.encode(content).tolist()
            except:
                pass
        
        memory = VectorMemory(
            id=memory_id,
            content=content,
            embedding=embedding,
            metadata=metadata or {},
            timestamp=time.time()
        )
        
        self.memories.append(memory)
        self._save_memories()
        
        return memory
    
    async def search(self, query: str, limit: int = 5) -> List[VectorMemory]:
        """Search memories using semantic similarity"""
        if not self.memories:
            return []
        
        # If embeddings available, use semantic search
        if self.embeddings_available and self.memories[0].embedding:
            try:
                query_embedding = self.model.encode(query).tolist()
                
                # Calculate similarities
                scored = []
                for memory in self.memories:
                    if memory.embedding:
                        similarity = self._cosine_similarity(query_embedding, memory.embedding)
                        scored.append((similarity, memory))
                
                # Sort by similarity
                scored.sort(key=lambda x: x[0], reverse=True)
                
                return [m for _, m in scored[:limit]]
            except:
                pass
        
        # Fallback to keyword search
        results = []
        query_lower = query.lower()
        
        for memory in reversed(self.memories):
            if query_lower in memory.content.lower():
                results.append(memory)
                if len(results) >= limit:
                    break
        
        return results
    
    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        dot_product = sum(x * y for x, y in zip(a, b))
        norm_a = sum(x ** 2 for x in a) ** 0.5
        norm_b = sum(x ** 2 for x in b) ** 0.5
        
        if norm_a == 0 or norm_b == 0:
            return 0
        
        return dot_product / (norm_a * norm_b)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics"""
        return {
            "total_memories": len(self.memories),
            "embeddings_available": self.embeddings_available,
            "memory_file": str(self.db_path)
        }
