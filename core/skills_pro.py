"""
Professional Skills System - Inspired by Hermes Agent

Features:
- Auto-creates skills from complex tasks
- Skills improve over time
- Skills persist across sessions
- Skills can be shared
- Skills have success metrics
"""
import json
import time
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class Skill:
    """A learned skill"""
    id: str
    name: str
    description: str
    category: str  # coding, research, writing, etc.
    task_pattern: str  # What kind of task this solves
    solution_template: str  # How to solve it
    tools_used: List[str]
    examples: List[Dict[str, str]]
    created_at: float
    updated_at: float
    used_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    avg_time_ms: float = 0
    improvements: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)


class ProfessionalSkillManager:
    """
    Professional skill system inspired by Hermes Agent
    
    Features:
    - Auto-creates skills from complex tasks (2+ tools)
    - Skills improve when better solutions found
    - Skills track success/failure rates
    - Skills can be exported/imported
    - Skills persist across sessions
    """
    
    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.skills_dir = self.workspace / "skills"
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        
        self.skills: Dict[str, Skill] = {}
        self._load_skills()
    
    def _load_skills(self):
        """Load skills from disk"""
        for skill_file in self.skills_dir.glob("*.json"):
            try:
                data = json.loads(skill_file.read_text())
                skill = Skill(**data)
                self.skills[skill.id] = skill
            except Exception as e:
                print(f"Error loading skill {skill_file}: {e}")
    
    def _save_skill(self, skill: Skill):
        """Save skill to disk"""
        skill_file = self.skills_dir / f"{skill.id}.json"
        skill_file.write_text(json.dumps(asdict(skill), indent=2))
    
    async def maybe_create_skill(
        self,
        task: str,
        solution: str,
        tools_used: List[str],
        execution_time_ms: float = 0,
        success: bool = True
    ) -> Optional[Skill]:
        """
        Create a skill if the task was complex enough
        
        Criteria for skill creation:
        - Used 2+ tools
        - Task is generalizable
        - Similar skill doesn't already exist
        """
        # Only create for complex tasks
        if len(tools_used) < 2:
            return None
        
        # Check if similar skill exists
        existing = self.find_similar_skill(task)
        if existing:
            # Improve existing skill
            await self._improve_skill(existing, solution, tools_used, execution_time_ms, success)
            return existing
        
        # Categorize the task
        category = self._categorize_task(task)
        
        # Create new skill
        skill = Skill(
            id=hashlib.md5(f"{task}{time.time()}".encode()).hexdigest()[:12],
            name=self._generate_name(task),
            description=task[:300],
            category=category,
            task_pattern=self._extract_pattern(task),
            solution_template=self._extract_template(solution),
            tools_used=list(set(tools_used)),
            examples=[{
                "input": task[:300],
                "output": solution[:300],
                "timestamp": time.time()
            }],
            created_at=time.time(),
            updated_at=time.time(),
            used_count=1,
            success_count=1 if success else 0,
            failure_count=0 if success else 1,
            avg_time_ms=execution_time_ms,
            tags=self._extract_tags(task)
        )
        
        self.skills[skill.id] = skill
        self._save_skill(skill)
        
        print(f"✨ New skill created: {skill.name} ({skill.category})")
        return skill
    
    def _categorize_task(self, task: str) -> str:
        """Categorize a task"""
        task_lower = task.lower()
        
        categories = {
            "coding": ["code", "program", "script", "function", "debug", "fix", "implement"],
            "research": ["research", "find", "search", "learn", "analyze", "compare"],
            "writing": ["write", "draft", "create", "compose", "edit", "proofread"],
            "data": ["data", "csv", "json", "analyze", "process", "transform"],
            "web": ["web", "browse", "scrape", "fetch", "download"],
            "system": ["system", "file", "directory", "install", "configure"],
            "creative": ["creative", "design", "image", "art", "music"]
        }
        
        for category, keywords in categories.items():
            if any(kw in task_lower for kw in keywords):
                return category
        
        return "general"
    
    def _generate_name(self, task: str) -> str:
        """Generate a skill name"""
        # Extract key action and object
        words = task.split()[:6]
        name = "_".join(w.lower() for w in words if len(w) > 2)
        return name[:40]
    
    def _extract_pattern(self, task: str) -> str:
        """Extract task pattern for matching"""
        keywords = []
        important_words = [
            "weather", "stock", "define", "convert", "search", "find",
            "create", "write", "calculate", "analyze", "build", "fix",
            "install", "configure", "deploy", "test", "debug"
        ]
        for word in important_words:
            if word in task.lower():
                keywords.append(word)
        return " ".join(keywords) if keywords else task[:50]
    
    def _extract_template(self, solution: str) -> str:
        """Extract solution template"""
        return solution[:500]
    
    def _extract_tags(self, task: str) -> List[str]:
        """Extract tags from task"""
        tags = []
        tag_keywords = {
            "python": ["python", "pip", "django", "flask"],
            "javascript": ["javascript", "node", "npm", "react"],
            "web": ["web", "html", "css", "browser"],
            "data": ["data", "csv", "json", "api"],
            "system": ["system", "linux", "windows", "mac"]
        }
        
        task_lower = task.lower()
        for tag, keywords in tag_keywords.items():
            if any(kw in task_lower for kw in keywords):
                tags.append(tag)
        
        return tags
    
    def find_similar_skill(self, task: str) -> Optional[Skill]:
        """Find a skill that matches the task"""
        task_lower = task.lower()
        
        best_match = None
        best_score = 0
        
        for skill in self.skills.values():
            # Calculate similarity
            pattern_words = set(skill.task_pattern.lower().split())
            task_words = set(task_lower.split())
            
            # Jaccard similarity
            intersection = pattern_words & task_words
            union = pattern_words | task_words
            
            if union:
                score = len(intersection) / len(union)
                
                # Boost score for same category
                if self._categorize_task(task) == skill.category:
                    score += 0.2
                
                if score > best_score and score >= 0.3:
                    best_score = score
                    best_match = skill
        
        return best_match
    
    async def _improve_skill(
        self,
        skill: Skill,
        new_solution: str,
        tools_used: List[str],
        execution_time_ms: float,
        success: bool
    ):
        """Improve an existing skill"""
        skill.used_count += 1
        skill.updated_at = time.time()
        
        if success:
            skill.success_count += 1
        else:
            skill.failure_count += 1
        
        # Update average time
        skill.avg_time_ms = (
            (skill.avg_time_ms * (skill.used_count - 1) + execution_time_ms) 
            / skill.used_count
        )
        
        # Update tools
        skill.tools_used = list(set(skill.tools_used + tools_used))
        
        # Add new example
        skill.examples.append({
            "input": "Additional usage",
            "output": new_solution[:300],
            "timestamp": time.time(),
            "success": success
        })
        
        # Keep only last 10 examples
        skill.examples = skill.examples[-10:]
        
        # Record improvement
        skill.improvements.append(f"Improved at {time.time()}")
        
        self._save_skill(skill)
        print(f"🔄 Skill improved: {skill.name} (success rate: {skill.success_count/skill.used_count:.0%})")
    
    def get_context(self, task: str) -> str:
        """Get skill context for a task"""
        relevant = self.get_relevant_skills(task)
        
        if not relevant:
            return ""
        
        context = "Previously learned skills:\n"
        for skill in relevant:
            success_rate = skill.success_count / max(skill.used_count, 1)
            context += f"- {skill.name} ({skill.category}, {success_rate:.0%} success)\n"
            context += f"  {skill.description[:100]}\n"
            if skill.examples:
                context += f"  Example: {skill.examples[-1]['output'][:100]}\n"
        
        return context
    
    def get_relevant_skills(self, task: str, limit: int = 3) -> List[Skill]:
        """Get skills relevant to a task"""
        task_lower = task.lower()
        scored_skills = []
        
        for skill in self.skills.values():
            pattern_words = set(skill.task_pattern.lower().split())
            task_words = set(task_lower.split())
            
            intersection = pattern_words & task_words
            score = len(intersection)
            
            if score > 0:
                scored_skills.append((score, skill))
        
        scored_skills.sort(key=lambda x: x[0], reverse=True)
        return [skill for _, skill in scored_skills[:limit]]
    
    def list_skills(self) -> List[Dict]:
        """List all skills"""
        return [
            {
                "id": s.id,
                "name": s.name,
                "description": s.description[:100],
                "category": s.category,
                "used_count": s.used_count,
                "success_rate": s.success_count / max(s.used_count, 1),
                "tools": s.tools_used,
                "tags": s.tags
            }
            for s in sorted(self.skills.values(), key=lambda x: x.used_count, reverse=True)
        ]
    
    def export_skill(self, skill_id: str) -> Optional[Dict]:
        """Export a skill for sharing"""
        skill = self.skills.get(skill_id)
        if skill:
            return asdict(skill)
        return None
    
    def import_skill(self, skill_data: Dict) -> Skill:
        """Import a shared skill"""
        skill = Skill(**skill_data)
        self.skills[skill.id] = skill
        self._save_skill(skill)
        return skill
    
    def get_stats(self) -> Dict[str, Any]:
        """Get skill statistics"""
        if not self.skills:
            return {"total_skills": 0}
        
        skills = list(self.skills.values())
        total_used = sum(s.used_count for s in skills)
        total_success = sum(s.success_count for s in skills)
        
        return {
            "total_skills": len(skills),
            "total_usage": total_used,
            "overall_success_rate": total_success / max(total_used, 1),
            "categories": list(set(s.category for s in skills)),
            "most_used": max(skills, key=lambda x: x.used_count).name if skills else None
        }
