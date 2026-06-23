"""
Agent orchestrator - Core agent loop
"""
import json
import time
import asyncio
from typing import AsyncIterator, Callable, Dict, List, Optional, Any
from dataclasses import dataclass

from .llm import LLMProvider, Message, ToolDefinition, LLMResponse
from .context import ConversationContext, ToolCall
from ..tools.registry import ToolRegistry
from ..tools.base import ToolResult


@dataclass
class AgentConfig:
    """Configuration for the agent"""
    system_prompt: Optional[str] = None
    max_tool_rounds: int = 20
    max_tokens: int = 8192
    temperature: float = 0.7
    stream: bool = True


class Orchestrator:
    """
    Main agent orchestrator - handles the agent loop
    
    The loop works like this:
    1. User sends a message
    2. Message is added to context
    3. Context + tools are sent to LLM
    4. If LLM wants to use tools:
       a. Execute each tool
       b. Add results to context
       c. Go back to step 3
    5. If LLM returns final response:
       a. Return response to user
    """
    
    DEFAULT_SYSTEM_PROMPT = """You are a helpful AI assistant with access to tools.

You can:
- Execute bash commands in a sandbox environment
- Read and write files in the workspace
- Search the web for information
- Fetch web page content
- Generate images (requires API key)
- Ask the user clarifying questions

When given a task:
1. Break it down into clear steps
2. Use tools to accomplish each step
3. Verify your work when possible
4. Report back with clear results

Guidelines:
- Be thorough but efficient
- Explain what you're doing and why
- If unsure about something, ask the user for clarification
- Test your work when possible (e.g., run code you write)
- Handle errors gracefully and try alternative approaches
- When writing code, make it clean and well-documented

You are working in a sandboxed workspace. Files you create are visible to the user.
Always provide clear, helpful responses."""
    
    def __init__(
        self,
        llm_provider: LLMProvider,
        tool_registry: ToolRegistry,
        config: AgentConfig = None
    ):
        self.llm = llm_provider
        self.tools = tool_registry
        self.config = config or AgentConfig()
        self.context = ConversationContext()
        
        if not self.config.system_prompt:
            self.config.system_prompt = self.DEFAULT_SYSTEM_PROMPT
    
    async def process_message(
        self, 
        user_message: str,
        on_tool_start: Callable = None,
        on_tool_end: Callable = None,
        on_token: Callable = None
    ) -> str:
        """
        Process a user message and return the agent's response
        
        Args:
            user_message: The user's message
            on_tool_start: Callback when tool execution starts
            on_tool_end: Callback when tool execution ends
            on_token: Callback for streaming tokens
        
        Returns:
            The agent's final response
        """
        # Add user message to context
        self.context.add_user_message(user_message)
        
        # Get tool definitions for LLM
        tool_definitions = self._get_tool_definitions()
        
        # Agent loop - continue until LLM stops calling tools
        rounds = 0
        while rounds < self.config.max_tool_rounds:
            rounds += 1
            
            # Call LLM
            response = await self._call_llm(tool_definitions)
            
            # Check if LLM wants to use tools
            if response.tool_calls:
                # Process tool calls
                tool_results = await self._process_tool_calls(
                    response.tool_calls,
                    on_tool_start=on_tool_start,
                    on_tool_end=on_tool_end
                )
                
                # Add assistant message with tool calls to context
                self.context.add_assistant_message(
                    response.content or "",
                    tool_calls=tool_results
                )
                
                # Add tool results to context
                self.context.add_tool_results(tool_results)
                
                # Continue the loop - LLM may want to call more tools
                continue
            
            else:
                # LLM returned a final response (no tool calls)
                self.context.add_assistant_message(response.content)
                
                # Track token usage
                if response.usage:
                    self.context.total_tokens_used += response.usage.get("completion_tokens", 0)
                
                return response.content
        
        # Max rounds exceeded
        return "I've reached the maximum number of tool operations. Please continue with a new message."
    
    async def process_message_stream(
        self,
        user_message: str,
        on_tool_start: Callable = None,
        on_tool_end: Callable = None
    ) -> AsyncIterator[str]:
        """
        Process a message with streaming response
        """
        self.context.add_user_message(user_message)
        tool_definitions = self._get_tool_definitions()
        
        rounds = 0
        while rounds < self.config.max_tool_rounds:
            rounds += 1
            
            # For streaming, we need to handle tool calls differently
            # First, get a non-streaming response to check for tool calls
            response = await self._call_llm(tool_definitions)
            
            if response.tool_calls:
                # Process tool calls
                tool_results = await self._process_tool_calls(
                    response.tool_calls,
                    on_tool_start=on_tool_start,
                    on_tool_end=on_tool_end
                )
                
                self.context.add_assistant_message(
                    response.content or "",
                    tool_calls=tool_results
                )
                self.context.add_tool_results(tool_results)
                continue
            
            else:
                # No tool calls - stream the response
                # We already have the full response, yield it in chunks
                content = response.content
                
                # Yield in chunks for streaming effect
                chunk_size = 20
                for i in range(0, len(content), chunk_size):
                    yield content[i:i + chunk_size]
                    await asyncio.sleep(0.02)  # Small delay for streaming effect
                
                self.context.add_assistant_message(content)
                return
        
        yield "I've reached the maximum number of tool operations."
    
    async def _call_llm(self, tool_definitions: List[ToolDefinition]) -> LLMResponse:
        """Call the LLM with current context"""
        messages = self.context.get_messages_for_llm()
        
        return await self.llm.chat(
            messages=[Message(role=m["role"], content=m["content"]) for m in messages],
            tools=tool_definitions if tool_definitions else None,
            system=self.config.system_prompt
        )
    
    async def _process_tool_calls(
        self,
        tool_calls: List[Dict],
        on_tool_start: Callable = None,
        on_tool_end: Callable = None
    ) -> List[ToolCall]:
        """Process and execute tool calls"""
        results = []
        
        for tc in tool_calls:
            function = tc.get("function", {})
            tool_name = function.get("name")
            arguments_str = function.get("arguments", "{}")
            
            # Parse arguments
            try:
                arguments = json.loads(arguments_str) if isinstance(arguments_str, str) else arguments_str
            except json.JSONDecodeError:
                arguments = {}
            
            # Create tool call record
            tool_call = ToolCall(
                id=tc.get("id", f"call_{id(tc)}"),
                name=tool_name,
                arguments=arguments
            )
            
            # Notify tool start
            if on_tool_start:
                await on_tool_start(tool_name, arguments)
            
            # Execute tool
            start_time = time.time()
            try:
                tool_result = await self.tools.execute(tool_name, **arguments)
                tool_call.result = str(tool_result)
                tool_call.success = tool_result.success
            except Exception as e:
                tool_call.result = f"Error: {str(e)}"
                tool_call.success = False
            
            tool_call.duration_ms = (time.time() - start_time) * 1000
            
            # Notify tool end
            if on_tool_end:
                await on_tool_end(tool_name, tool_call.result, tool_call.success)
            
            results.append(tool_call)
        
        return results
    
    def _get_tool_definitions(self) -> List[ToolDefinition]:
        """Get tool definitions for LLM"""
        definitions = self.tools.get_definitions()
        return [
            ToolDefinition(
                name=d["name"],
                description=d["description"],
                parameters=d["parameters"]
            )
            for d in definitions
        ]
    
    def clear_context(self):
        """Clear conversation context"""
        self.context.clear()
    
    def get_context_summary(self) -> Dict[str, Any]:
        """Get summary of current context"""
        return self.context.to_dict()
