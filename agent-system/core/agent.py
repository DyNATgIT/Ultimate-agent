"""
High-level Agent interface
"""
import os
from typing import AsyncIterator, Callable, Dict, Any, Optional

from .llm import LLMProvider, get_provider
from .orchestrator import Orchestrator, AgentConfig
from .uncensored import get_uncensored_model, UNCENSORED_SYSTEM_PROMPTS, get_recommended_model
from ..tools.registry import ToolRegistry


class Agent:
    """
    High-level Agent interface
    
    Usage:
        # Standard model
        agent = Agent.create(provider="ollama", model="llama3.1")
        
        # Uncensored model
        agent = Agent.create_uncensored(model="dolphin-mistral")
        
        # Auto-select best uncensored model
        agent = Agent.create_uncensored(vram_gb=8, use_case="coding")
    """
    
    def __init__(
        self,
        llm_provider: LLMProvider,
        config: AgentConfig = None,
        workspace_dir: str = None,
        uncensored: bool = False
    ):
        self.workspace_dir = workspace_dir or os.path.expanduser("~/agent-workspace")
        os.makedirs(self.workspace_dir, exist_ok=True)
        
        self.config = config or AgentConfig()
        self.tools = ToolRegistry(self.workspace_dir)
        self.orchestrator = Orchestrator(llm_provider, self.tools, self.config)
        self.uncensored = uncensored
    
    @classmethod
    def create(
        cls,
        provider: str = "ollama",
        model: str = None,
        workspace_dir: str = None,
        **kwargs
    ) -> "Agent":
        """
        Create an agent with the specified provider
        
        Args:
            provider: LLM provider name ("ollama", "openai", "anthropic")
            model: Model name (provider-specific)
            workspace_dir: Workspace directory path
            **kwargs: Additional provider arguments
        
        Returns:
            Agent instance
        """
        # Default models per provider
        default_models = {
            "ollama": "llama3.1",
            "openai": "gpt-4o",
            "anthropic": "claude-sonnet-4-20250514"
        }
        
        if model is None:
            model = default_models.get(provider, "llama3.1")
        
        # Get LLM provider
        llm_provider = get_provider(provider, model=model, **kwargs)
        
        return cls(llm_provider, workspace_dir=workspace_dir)
    
    @classmethod
    def create_uncensored(
        cls,
        model: str = None,
        vram_gb: int = 8,
        use_case: str = "general",
        workspace_dir: str = None,
        **kwargs
    ) -> "Agent":
        """
        Create an agent with an uncensored model
        
        Args:
            model: Specific uncensored model name (e.g., "dolphin-mistral")
            vram_gb: Available VRAM in GB (for auto-selection)
            use_case: Use case for auto-selection ("general", "coding", "creative")
            workspace_dir: Workspace directory path
            **kwargs: Additional provider arguments
        
        Returns:
            Agent instance with uncensored model
        """
        # Auto-select model if not specified
        if model is None:
            recommended = get_recommended_model(vram_gb, use_case)
            model = recommended.name
            print(f"Selected uncensored model: {recommended.display_name}")
            print(f"  Size: {recommended.size}")
            print(f"  Best for: {', '.join(recommended.best_for)}")
            print(f"  VRAM required: {recommended.vram_required}")
        
        # Get model info
        model_info = get_uncensored_model(model)
        if model_info:
            print(f"\nUsing: {model_info.display_name}")
            print(f"  {model_info.description}")
        
        # Set appropriate system prompt
        system_prompt = UNCENSORED_SYSTEM_PROMPTS.get(use_case, UNCENSORED_SYSTEM_PROMPTS["general"])
        config = AgentConfig(system_prompt=system_prompt)
        
        # Create provider
        llm_provider = get_provider("ollama", model=model, **kwargs)
        
        return cls(llm_provider, config=config, workspace_dir=workspace_dir, uncensored=True)
    
    @classmethod
    def list_uncensored_models(cls) -> None:
        """Print available uncensored models"""
        from .uncensored import list_uncensored_models
        
        print("\n🎭 Available Uncensored Models:\n")
        print(f"{'Model':<35} {'Size':<20} {'Best For':<30} {'VRAM'}")
        print("-" * 100)
        
        for model in list_uncensored_models():
            best_for = ", ".join(model.best_for[:2])
            print(f"{model.name:<35} {model.size:<20} {best_for:<30} {model.vram_required}")
        
        print("\n💡 Usage:")
        print('  agent = Agent.create_uncensored(model="dolphin-mistral")')
        print('  agent = Agent.create_uncensored(vram_gb=8, use_case="coding")')
    
    async def chat(
        self,
        message: str,
        on_tool_start: Callable = None,
        on_tool_end: Callable = None,
        on_token: Callable = None
    ) -> str:
        """
        Send a message and get a response
        
        Args:
            message: User message
            on_tool_start: Callback for tool start (name, args)
            on_tool_end: Callback for tool end (name, result, success)
            on_token: Callback for streaming tokens
        
        Returns:
            Agent's response
        """
        return await self.orchestrator.process_message(
            message,
            on_tool_start=on_tool_start,
            on_tool_end=on_tool_end,
            on_token=on_token
        )
    
    async def chat_stream(
        self,
        message: str,
        on_tool_start: Callable = None,
        on_tool_end: Callable = None
    ) -> AsyncIterator[str]:
        """
        Send a message and get a streaming response
        
        Args:
            message: User message
            on_tool_start: Callback for tool start
            on_tool_end: Callback for tool end
        
        Yields:
            Response tokens
        """
        async for token in self.orchestrator.process_message_stream(
            message,
            on_tool_start=on_tool_start,
            on_tool_end=on_tool_end
        ):
            yield token
    
    def clear_history(self):
        """Clear conversation history"""
        self.orchestrator.clear_context()
    
    def get_history(self) -> Dict[str, Any]:
        """Get conversation history"""
        return self.orchestrator.get_context_summary()
    
    def set_system_prompt(self, prompt: str):
        """Set custom system prompt"""
        self.config.system_prompt = prompt
        self.orchestrator.config.system_prompt = prompt
