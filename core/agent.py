"""
Ultimate AI Agent - Main Agent Interface
Supports project-building mode with planning, self-reflection, and subagent spawning.
"""
import os
import sys
import asyncio
from pathlib import Path
from typing import AsyncIterator, Callable, Dict, Any, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.config import Config
from core.llm_router import LLMRouter, Message
from core.orchestrator_pro import ProjectOrchestrator, AgentConfig
from memory.manager import MemoryManager
from core.skills import SkillManager
from core.skills_loader import get_skills_loader
from core.user_model import UserModel
from core.scheduler import TaskScheduler
from tools.registry import ToolRegistry


class Agent:
    """
    Ultimate AI Agent with Memory + Skills + User Modeling + Scheduler
    Uses the enhanced ProjectOrchestrator for planning, reflection, and project building.
    """

    def __init__(
        self,
        workspace_dir: str = None,
        mode: str = "standard"
    ):
        self.workspace_dir = workspace_dir or str(Config.WORKSPACE_DIR)
        Path(self.workspace_dir).mkdir(parents=True, exist_ok=True)

        self.mode = mode

        self.llm = LLMRouter()
        self.tools = ToolRegistry(self.workspace_dir)
        self.memory = MemoryManager(self.workspace_dir)
        self.skills = SkillManager(self.workspace_dir)
        self.skills_loader = get_skills_loader(self.workspace_dir)
        self.user_model = UserModel(self.workspace_dir)
        self.scheduler = TaskScheduler(self.workspace_dir, agent=self)

        config = AgentConfig(
            system_prompt=Config.SYSTEM_PROMPTS.get(mode, Config.SYSTEM_PROMPTS["standard"]),
            max_tool_rounds=Config.MAX_TOOL_ROUNDS,
            max_tokens=Config.MAX_TOKENS,
            temperature=Config.TEMPERATURE,
            mode=mode,
        )

        # Use the enhanced ProjectOrchestrator with memory support
        self.orchestrator = ProjectOrchestrator(
            self.llm,
            self.tools,
            config,
            memory_manager=self.memory,
        )

        # Start scheduler background task
        self._scheduler_task = None

        # Log skills loaded
        skills_stats = self.skills_loader.get_stats()
        if skills_stats['total_skills'] > 0:
            print(f"Loaded {skills_stats['total_skills']} skills")

    async def chat(
        self,
        message: str,
        on_tool_start: Callable = None,
        on_tool_end: Callable = None
    ) -> str:
        """Send a message and get a response"""
        # Get context from memory, skills, and user model
        memory_context = self.memory.get_context(message)
        skill_context = self.skills.get_context(message)
        user_context = self.user_model.get_context()

        context = ""
        if memory_context:
            context += memory_context + "\n"
        if skill_context:
            context += skill_context + "\n"
        if user_context:
            context += user_context + "\n"

        response = await self.orchestrator.process_message(
            message,
            context=context.strip()
        )

        # Track tools used
        stats = self.orchestrator.get_stats()
        tools_used_count = stats.get("total_tool_calls", 0)

        # Store in memory
        self.memory.remember(
            f"User: {message}\nAssistant: {response[:500]}",
            memory_type="session",
            importance=0.5
        )

        # Update user model
        self.user_model.observe(message, response, [])

        # Maybe create skill if complex task
        if tools_used_count >= 2:
            await self.skills.maybe_create_skill(
                task=message,
                solution=response,
                tools_used=[]
            )

        return response

    async def chat_stream(
        self,
        message: str,
        on_tool_start: Callable = None,
        on_tool_end: Callable = None,
        on_thinking: Callable = None
    ) -> AsyncIterator[str]:
        """Send a message and stream the response"""
        # Set callbacks on orchestrator
        self.orchestrator.set_callbacks(
            on_tool_start=on_tool_start,
            on_tool_end=on_tool_end,
            on_thinking=on_thinking,
        )

        # Get context from memory, skills, and user model
        memory_context = self.memory.get_context(message)
        skill_context = self.skills.get_context(message)
        user_context = self.user_model.get_context()
        installed_skills_context = self.skills_loader.get_context(message)

        context = ""
        if memory_context:
            context += memory_context + "\n"
        if skill_context:
            context += skill_context + "\n"
        if user_context:
            context += user_context + "\n"
        if installed_skills_context:
            context += installed_skills_context + "\n"

        async for chunk in self.orchestrator.process_message_stream(
            message,
            context=context.strip()
        ):
            yield chunk

    def clear_history(self):
        """Clear conversation history"""
        self.orchestrator.clear_history()
        self.memory.clear_session()

    def get_status(self) -> Dict[str, Any]:
        """Get agent status"""
        return {
            "mode": self.mode,
            "workspace": self.workspace_dir,
            "memory": self.memory.get_stats(),
            "skills": self.skills.get_stats(),
            "installed_skills": self.skills_loader.get_stats(),
            "user_model": self.user_model.get_stats(),
            "tools": self.tools.list_tools(),
            "llm": self.llm.get_status(),
            "conversation": self.orchestrator.get_stats()
        }

    def set_mode(self, mode: str):
        """Change agent mode"""
        self.mode = mode
        self.orchestrator.set_mode(mode)

    def add_scheduled_task(self, name: str, prompt: str, schedule: str, description: str = ""):
        """Add a scheduled task"""
        return self.scheduler.add_task(name, prompt, schedule, description)

    def remove_scheduled_task(self, task_id: str):
        """Remove a scheduled task"""
        self.scheduler.remove_task(task_id)

    def list_scheduled_tasks(self):
        """List all scheduled tasks"""
        return self.scheduler.list_tasks()

    def get_scheduler_stats(self):
        """Get scheduler statistics"""
        return self.scheduler.get_stats()

    async def start_scheduler(self, check_interval: int = 60):
        """Start the background scheduler"""
        async def scheduler_loop():
            while True:
                await self.scheduler.check_and_run()
                await asyncio.sleep(check_interval)

        self._scheduler_task = asyncio.create_task(scheduler_loop())
        print(f"Scheduler started (checking every {check_interval}s)")

    def stop_scheduler(self):
        """Stop the background scheduler"""
        if self._scheduler_task:
            self._scheduler_task.cancel()
            self._scheduler_task = None
            print("Scheduler stopped")
