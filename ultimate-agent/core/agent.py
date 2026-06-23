"""
Ultimate AI Agent - Main Agent Interface
"""
import os
import sys
from pathlib import Path
from typing import AsyncIterator, Callable, Dict, Any, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.config import Config
from core.llm_router import LLMRouter, Message
from core.orchestrator import Orchestrator, AgentConfig
from memory.manager import MemoryManager
from tools.registry import ToolRegistry


class Agent:
    """
    Ultimate AI Agent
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
        
        config = AgentConfig(
            system_prompt=Config.SYSTEM_PROMPTS.get(mode, Config.SYSTEM_PROMPTS["standard"]),
            max_tool_rounds=Config.MAX_TOOL_ROUNDS,
            max_tokens=Config.MAX_TOKENS,
            temperature=Config.TEMPERATURE,
            mode=mode
        )
        
        self.orchestrator = Orchestrator(self.llm, self.tools, config)
    
    async def chat(
        self,
        message: str,
        on_tool_start: Callable = None,
        on_tool_end: Callable = None
    ) -> str:
        """Send a message and get a response"""
        context = self.memory.get_context(message)
        
        response = await self.orchestrator.process_message(
            message,
            on_tool_start=on_tool_start,
            on_tool_end=on_tool_end,
            context=context
        )
        
        self.memory.remember(
            f"User: {message}\nAssistant: {response[:500]}",
            memory_type="session",
            importance=0.5
        )
        
        return response
    
    async def chat_stream(
        self,
        message: str,
        on_tool_start: Callable = None,
        on_tool_end: Callable = None
    ) -> AsyncIterator[str]:
        """Send a message and stream the response"""
        context = self.memory.get_context(message)
        
        async for chunk in self.orchestrator.process_message_stream(
            message,
            on_tool_start=on_tool_start,
            on_tool_end=on_tool_end,
            context=context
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
            "tools": self.tools.list_tools(),
            "llm": self.llm.get_status(),
            "conversation": self.orchestrator.get_stats()
        }
    
    def set_mode(self, mode: str):
        """Change agent mode"""
        self.mode = mode
        self.orchestrator.config.system_prompt = Config.SYSTEM_PROMPTS.get(mode, Config.SYSTEM_PROMPTS["standard"])
