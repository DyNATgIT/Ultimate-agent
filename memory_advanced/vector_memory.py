"""
Vector Memory - Semantic search using Chroma

Features:
- Store memories as vectors
- Semantic similarity search
- Cross-session learning
- Auto-extraction of facts
"""
import json
import time
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class VectorMemory:
    """A memory stored as a vector"""
    id: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = 0
    importance: float = 0.5


class ChromaMemoryManager:
    """
    Vector-based memory using Chroma
    
    Features:
    - Semantic search (find similar memories)
    - Cross-session persistence
    - Importance scoring
    - Auto-cleanup of old memories
    """
    
    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.db_path = self.workspace / "chroma_db"
        self.db_path.mkdir(parents=True, exist_ok=True)
        
        self.client = None
        self.collection = None
        self.available = False
        
        self._init_chroma()
    
    def _init_chroma(self):
        """Initialize Chroma vector database"""
        try:
            import chromadb
            
            # Create persistent client
            self.client = chromadb.PersistentClient(path=str(self.db_path))
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name="agent_memory",
                metadata={"hnsw:space": "cosine"}
            )
            
            self.available = True
            print("✅ Chroma vector memory initialized")
            
        except ImportError:
            print("⚠️ Chroma not installed. Run: pip install chromadb")
        except Exception as e:
            print(f"⚠️ Chroma init error: {e}")
    
    async def add(self, content: str, metadata: Dict = None, importance: float = 0.5) -> str:
        """Add a memory with vector embedding"""
        if not self.available:
            return ""
        
        memory_id = hashlib.md5(f"{content}{time.time()}".encode()).hexdigest()[:12]
        
        try:
            # Add to Chroma
            self.collection.add(
                documents=[content],
                metadatas=[{
                    "timestamp": time.time(),
                    "importance": importance,
                    **(metadata or {})
                }],
                ids=[memory_id]
            )
            
            return memory_id
            
        except Exception as e:
            print(f"Vector memory add error: {e}")
            return ""
    
    async def search(self, query: str, limit: int = 5) -> List[Dict]:
        """Search memories using semantic similarity"""
        if not self.available:
            return []
        
        try:
            # Query Chroma
            results = self.collection.query(
                query_texts=[query],
                n_results=limit
            )
            
            # Format results
            memories = []
            if results and results['documents']:
                for i, doc in enumerate(results['documents'][0]):
                    memories.append({
                        "id": results['ids'][0][i],
                        "content": doc,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "distance": results['distances'][0][i] if results['distances'] else 0
                    })
            
            return memories
            
        except Exception as e:
            print(f"Vector memory search error: {e}")
            return []
    
    async def get_context(self, query: str, limit: int = 3) -> str:
        """Get relevant context for a query"""
        memories = await self.search(query, limit)
        
        if not memories:
            return ""
        
        context = "Relevant memories:\n"
        for mem in memories:
            content = mem['content'][:200]
            context += f"- {content}\n"
        
        return context
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics"""
        if not self.available:
            return {"available": False}
        
        try:
            count = self.collection.count()
            return {
                "available": True,
                "total_memories": count,
                "engine": "Chroma"
            }
        except:
            return {"available": False}
    
    def clear(self):
        """Clear all memories"""
        if self.available:
            try:
                self.client.delete_collection("agent_memory")
                self.collection = self.client.get_or_create_collection(
                    name="agent_memory",
                    metadata={"hnsw:space": "cosine"}
                )
            except:
                pass


# Global instance
_vector_memory = None

def get_vector_memory(workspace_dir: str = None) -> ChromaMemoryManager:
    """Get the global vector memory instance"""
    global _vector_memory
    if _vector_memory is None:
        workspace = workspace_dir or str(Path.home() / "ultimate-agent-workspace")
        _vector_memory = ChromaMemoryManager(workspace)
    return _vector_memory
