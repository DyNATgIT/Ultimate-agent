"""
Skills Loader - Loads installed skills into the agent
"""
import json
from pathlib import Path
from typing import List, Dict, Any, Optional


class SkillsLoader:
    """
    Loads and manages installed skills
    
    Skills are stored in skills_installed/ directory
    Each skill has:
    - SKILL.md: The skill instructions
    - meta.json: Metadata about the skill
    """
    
    def __init__(self, workspace_dir: str = None):
        self.workspace = Path(workspace_dir) if workspace_dir else Path(__file__).parent.parent
        self.skills_dir = self.workspace / "skills_installed"
        self.skills: Dict[str, Dict] = {}
        self._load_skills()
    
    def _load_skills(self):
        """Load all installed skills"""
        if not self.skills_dir.exists():
            return
        
        for skill_dir in self.skills_dir.iterdir():
            if skill_dir.is_dir():
                skill_file = skill_dir / "SKILL.md"
                meta_file = skill_dir / "meta.json"
                
                if skill_file.exists():
                    content = skill_file.read_text(encoding='utf-8')
                    
                    # Load metadata
                    meta = {}
                    if meta_file.exists():
                        try:
                            meta = json.loads(meta_file.read_text())
                        except:
                            pass
                    
                    self.skills[skill_dir.name] = {
                        "name": meta.get("name", skill_dir.name),
                        "content": content,
                        "source": meta.get("source", "unknown"),
                        "path": str(skill_dir)
                    }
    
    def get_skill(self, name: str) -> Optional[Dict]:
        """Get a specific skill"""
        return self.skills.get(name)
    
    def list_skills(self) -> List[Dict]:
        """List all skills"""
        return [
            {
                "name": s["name"],
                "source": s["source"],
                "content_length": len(s["content"])
            }
            for s in self.skills.values()
        ]
    
    def get_relevant_skills(self, query: str, limit: int = 3) -> List[Dict]:
        """Get skills relevant to a query"""
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        scored_skills = []
        
        for name, skill in self.skills.items():
            content_lower = skill["content"].lower()
            
            # Check if query words appear in skill content
            score = sum(1 for word in query_words if word in content_lower)
            
            # Boost score for matching skill name
            if name in query_lower:
                score += 5
            
            if score > 0:
                scored_skills.append((score, skill))
        
        # Sort by score
        scored_skills.sort(key=lambda x: x[0], reverse=True)
        
        return [skill for _, skill in scored_skills[:limit]]
    
    def get_context(self, query: str) -> str:
        """Get relevant skills context for a query"""
        relevant = self.get_relevant_skills(query)
        
        if not relevant:
            return ""
        
        context_parts = ["Relevant skills for this task:"]
        for skill in relevant:
            # Truncate content for context
            content_preview = skill["content"][:500]
            context_parts.append(f"\n--- {skill['name']} ---\n{content_preview}")
        
        return "\n".join(context_parts)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get skills statistics"""
        sources = {}
        for skill in self.skills.values():
            source = skill["source"]
            sources[source] = sources.get(source, 0) + 1
        
        return {
            "total_skills": len(self.skills),
            "sources": sources,
            "skills_dir": str(self.skills_dir)
        }


# Singleton instance
_skills_loader = None

def get_skills_loader(workspace_dir: str = None) -> SkillsLoader:
    """Get the global skills loader instance"""
    global _skills_loader
    if _skills_loader is None:
        _skills_loader = SkillsLoader(workspace_dir)
    return _skills_loader
