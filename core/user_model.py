"""
User Modeling - Learns your preferences over time

The agent tracks:
- Communication style preferences
- Technical skill level
- Common tasks
- Time patterns
- Tool preferences
- Response format preferences
"""
import json
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field, asdict


@dataclass
class UserPreferences:
    """User preferences learned over time"""
    # Communication style
    preferred_verbosity: str = "medium"  # short, medium, detailed
    technical_level: str = "intermediate"  # beginner, intermediate, advanced
    preferred_language: str = "en"
    
    # Task patterns
    common_tasks: List[str] = field(default_factory=list)
    favorite_tools: List[str] = field(default_factory=list)
    
    # Response preferences
    likes_code_examples: bool = True
    likes_explanations: bool = True
    prefers_bullet_points: bool = False
    
    # Time patterns
    most_active_hours: List[int] = field(default_factory=list)
    
    # Learning
    total_interactions: int = 0
    last_updated: float = 0


class UserModel:
    """
    Learns and adapts to user preferences
    
    How it works:
    1. Observes user interactions
    2. Extracts patterns and preferences
    3. Updates user model
    4. Uses model to personalize responses
    """
    
    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.model_file = self.workspace / "user_model.json"
        self.preferences = UserPreferences()
        self._load_model()
    
    def _load_model(self):
        """Load user model from disk"""
        if self.model_file.exists():
            try:
                data = json.loads(self.model_file.read_text())
                self.preferences = UserPreferences(**data)
            except:
                self.preferences = UserPreferences()
    
    def _save_model(self):
        """Save user model to disk"""
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.model_file.write_text(json.dumps(asdict(self.preferences), indent=2))
    
    def observe(self, user_message: str, agent_response: str, tools_used: List[str]):
        """
        Observe an interaction and learn from it
        """
        prefs = self.preferences
        
        # Update interaction count
        prefs.total_interactions += 1
        prefs.last_updated = time.time()
        
        # Track common words/tasks
        words = user_message.lower().split()
        task_keywords = ["weather", "stock", "define", "convert", "search", "create", "write", "help"]
        for keyword in task_keywords:
            if keyword in words and keyword not in prefs.common_tasks:
                prefs.common_tasks.append(keyword)
                if len(prefs.common_tasks) > 10:
                    prefs.common_tasks.pop(0)
        
        # Track favorite tools
        for tool in tools_used:
            if tool not in prefs.favorite_tools:
                prefs.favorite_tools.append(tool)
                if len(prefs.favorite_tools) > 10:
                    prefs.favorite_tools.pop(0)
        
        # Analyze verbosity preference
        if len(user_message) < 20:
            # User sends short messages
            prefs.preferred_verbosity = "short"
        elif len(user_message) > 100:
            # User sends detailed messages
            prefs.preferred_verbosity = "detailed"
        
        # Analyze technical level
        technical_words = ["api", "function", "variable", "algorithm", "database", "server", "code"]
        tech_count = sum(1 for word in words if word in technical_words)
        if tech_count >= 2:
            prefs.technical_level = "advanced"
        elif tech_count == 1:
            prefs.technical_level = "intermediate"
        
        # Track active hours
        current_hour = int(time.strftime("%H"))
        if current_hour not in prefs.most_active_hours:
            prefs.most_active_hours.append(current_hour)
            if len(prefs.most_active_hours) > 5:
                prefs.most_active_hours.pop(0)
        
        # Save model
        self._save_model()
    
    def get_context(self) -> str:
        """
        Get user context for personalizing responses
        """
        prefs = self.preferences
        
        if prefs.total_interactions < 3:
            return ""  # Not enough data yet
        
        context = "User preferences:\n"
        
        # Verbosity
        if prefs.preferred_verbosity == "short":
            context += "- Prefers brief, concise answers\n"
        elif prefs.preferred_verbosity == "detailed":
            context += "- Prefers detailed, comprehensive answers\n"
        
        # Technical level
        if prefs.technical_level == "advanced":
            context += "- Advanced technical user, can use technical terms\n"
        elif prefs.technical_level == "beginner":
            context += "- Beginner user, explain things simply\n"
        
        # Common tasks
        if prefs.common_tasks:
            context += f"- Common tasks: {', '.join(prefs.common_tasks[:5])}\n"
        
        # Favorite tools
        if prefs.favorite_tools:
            context += f"- Frequently uses: {', '.join(prefs.favorite_tools[:3])}\n"
        
        # Response preferences
        if prefs.likes_code_examples:
            context += "- Likes code examples\n"
        if prefs.likes_explanations:
            context += "- Likes explanations\n"
        
        return context
    
    def get_stats(self) -> Dict[str, Any]:
        """Get user model statistics"""
        prefs = self.preferences
        return {
            "total_interactions": prefs.total_interactions,
            "verbosity": prefs.preferred_verbosity,
            "technical_level": prefs.technical_level,
            "common_tasks": prefs.common_tasks[:5],
            "favorite_tools": prefs.favorite_tools[:5],
            "last_updated": prefs.last_updated
        }
    
    def reset(self):
        """Reset user model"""
        self.preferences = UserPreferences()
        self._save_model()
