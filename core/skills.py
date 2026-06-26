"""
Skill System - Auto-creates skills from complex tasks

When the agent solves a complex task, it can save the solution
as a reusable "skill" for future similar tasks.
"""
import json
import time
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict


@dataclass
class Skill:
    """A learned skill"""
    id: str
    name: str
    description: str
    task_pattern: str  # What kind of task this skill solves
    solution_template: str  # How to solve it
    tools_used: List[str]
    examples: List[Dict[str, str]]  # [{input, output}]
    created_at: float
    used_count: int = 0
    success_rate: float = 1.0


class SkillManager:
    """
    Manages learned skills
    
    Skills are created when:
    1. A complex task is solved (3+ tool calls)
    2. The user explicitly asks to save a solution
    3. A pattern is detected across multiple similar tasks
    """
    
    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.skills_dir = self.workspace / "skills"
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        
        # Load existing skills
        self.skills: Dict[str, Skill] = {}
        self._load_skills()
    
    def _load_skills(self):
        """Load skills from disk"""
        for skill_file in self.skills_dir.glob("*.json"):
            try:
                data = json.loads(skill_file.read_text())
                skill = Skill(**data)
                self.skills[skill.id] = skill
            except:
                continue
    
    def _save_skill(self, skill: Skill):
        """Save skill to disk"""
        skill_file = self.skills_dir / f"{skill.id}.json"
        skill_file.write_text(json.dumps(asdict(skill), indent=2))
    
    async def maybe_create_skill(
        self,
        task: str,
        solution: str,
        tools_used: List[str]
    ) -> Optional[Skill]:
        """
        Create a skill if the task was complex enough
        """
        # Only create skills for complex tasks (2+ tools)
        if len(tools_used) < 2:
            return None
        
        # Check if similar skill already exists
        existing = self.find_similar_skill(task)
        if existing:
            # Update existing skill with new example
            existing.examples.append({
                "input": task[:200],
                "output": solution[:200]
            })
            existing.used_count += 1
            self._save_skill(existing)
            return existing
        
        # Create new skill
        skill = Skill(
            id=hashlib.md5(f"{task}{time.time()}".encode()).hexdigest()[:12],
            name=self._generate_name(task),
            description=task[:200],
            task_pattern=self._extract_pattern(task),
            solution_template=self._extract_template(solution),
            tools_used=list(set(tools_used)),
            examples=[{"input": task[:200], "output": solution[:200]}],
            created_at=time.time()
        )
        
        self.skills[skill.id] = skill
        self._save_skill(skill)
        
        return skill
    
    def _generate_name(self, task: str) -> str:
        """Generate a skill name from task"""
        words = task.split()[:5]
        return "_".join(w.lower() for w in words if len(w) > 2)[:30]
    
    def _extract_pattern(self, task: str) -> str:
        """Extract task pattern for matching"""
        # Simple keyword extraction
        keywords = []
        important_words = ["weather", "stock", "define", "convert", "search", "find", "create", "write"]
        for word in important_words:
            if word in task.lower():
                keywords.append(word)
        return " ".join(keywords) if keywords else task[:50]
    
    def _extract_template(self, solution: str) -> str:
        """Extract solution template"""
        return solution[:300]
    
    def find_similar_skill(self, task: str) -> Optional[Skill]:
        """Find a skill that matches the task"""
        task_lower = task.lower()
        
        best_match = None
        best_score = 0
        
        for skill in self.skills.values():
            # Check pattern match
            pattern_words = skill.task_pattern.lower().split()
            score = sum(1 for word in pattern_words if word in task_lower)
            
            if score > best_score and score >= 1:
                best_score = score
                best_match = skill
        
        return best_match
    
    def get_relevant_skills(self, task: str, limit: int = 3) -> List[Skill]:
        """Get skills relevant to a task"""
        task_lower = task.lower()
        scored_skills = []
        
        for skill in self.skills.values():
            pattern_words = skill.task_pattern.lower().split()
            score = sum(1 for word in pattern_words if word in task_lower)
            if score > 0:
                scored_skills.append((score, skill))
        
        # Sort by relevance
        scored_skills.sort(key=lambda x: x[0], reverse=True)
        
        return [skill for _, skill in scored_skills[:limit]]
    
    def get_context(self, task: str) -> str:
        """Get skill context for a task"""
        relevant = self.get_relevant_skills(task)
        
        if not relevant:
            return ""
        
        context = "Previously learned skills for similar tasks:\n"
        for skill in relevant:
            context += f"- {skill.name}: {skill.description[:100]}\n"
            if skill.examples:
                context += f"  Example: {skill.examples[-1]['output'][:100]}\n"
        
        return context
    
    def list_skills(self) -> List[Dict]:
        """List all skills"""
        return [
            {
                "id": s.id,
                "name": s.name,
                "description": s.description[:100],
                "used_count": s.used_count,
                "tools": s.tools_used
            }
            for s in self.skills.values()
        ]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get skill statistics"""
        return {
            "total_skills": len(self.skills),
            "total_usage": sum(s.used_count for s in self.skills.values()),
            "avg_success_rate": sum(s.success_rate for s in self.skills.values()) / max(len(self.skills), 1)
        }
