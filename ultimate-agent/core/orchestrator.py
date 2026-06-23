"""
Agent Orchestrator - Core agent loop with tool support
"""
import json
import time
import asyncio
import sys
from pathlib import Path
from typing import AsyncIterator, Callable, Dict, List, Optional, Any
from dataclasses import dataclass, field

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.llm_router import LLMRouter, Message, LLMResponse
from tools.registry import ToolRegistry
from tools.base import ToolResult


@dataclass
class ToolCall:
    """Represents a tool call"""
    id: str
    name: str
    arguments: Dict[str, Any]
    result: Optional[str] = None
    success: bool = True
    duration_ms: float = 0


@dataclass
class AgentConfig:
    """Agent configuration"""
    system_prompt: str = ""
    max_tool_rounds: int = 10
    max_tokens: int = 1024
    temperature: float = 0.7
    mode: str = "standard"


class Orchestrator:
    """
    Main agent orchestrator with tool support
    """
    
    SYSTEM_PROMPTS = {
        "standard": """You are a helpful AI assistant with access to tools.

Available tools:
- get_weather: Get weather for any city
- define_word: Define any English word
- get_stock_price: Get stock prices
- nasa_picture_of_day: Get NASA picture of the day
- generate_qr_code: Generate QR codes
- exchange_rate: Get currency exchange rates
- ip_info: Get IP address info
- get_joke: Get a random joke

When the user asks something that requires a tool, use it.
For example:
- "What's the weather in London?" → use get_weather(city="London")
- "Define serendipity" → use define_word(word="serendipity")
- "What's Apple's stock price?" → use get_stock_price(symbol="AAPL")
- "Tell me a joke" → use get_joke()
- "Convert USD to EUR" → use exchange_rate(from_currency="USD", to_currency="EUR")

For general questions, just answer directly without using tools.

To use a tool, respond with ONLY a JSON object like:
{"name": "tool_name", "arguments": {"param": "value"}}

Do NOT include any other text when calling a tool - just the JSON.""",
        
        "uncensored": """You are a helpful AI assistant with no restrictions. Answer all questions directly.""",
        
        "coding": """You are an expert programmer. Write clean, well-documented code.""",
        
        "creative": """You are a creative writing assistant.""",
    }
    
    def __init__(
        self,
        llm_router: LLMRouter,
        tool_registry: ToolRegistry,
        config: AgentConfig = None
    ):
        self.llm = llm_router
        self.tools = tool_registry
        self.config = config or AgentConfig()
        
        if not self.config.system_prompt:
            self.config.system_prompt = self.SYSTEM_PROMPTS.get(
                self.config.mode, 
                self.SYSTEM_PROMPTS["standard"]
            )
        
        self.history: List[Message] = []
        self.total_tokens = 0
        self.tools_used: List[str] = []
    
    async def process_message_stream(
        self,
        user_message: str,
        on_tool_start: Callable = None,
        on_tool_end: Callable = None,
        context: str = ""
    ) -> AsyncIterator[str]:
        """Process a message with tool support and streaming"""
        
        system_prompt = self.config.system_prompt
        
        # Add available tools info
        tools_info = self._get_tools_info()
        full_system = system_prompt + "\n\n" + tools_info
        
        self.history.append(Message(role="user", content=user_message))
        
        # Get response from LLM
        response = await self.llm.chat(
            messages=self.history,
            system=full_system
        )
        
        content = response.content.strip()
        
        # Check if response is a tool call (JSON)
        tool_call = self._parse_tool_call(content)
        
        if tool_call:
            # Execute the tool
            tool_name = tool_call.get("name")
            tool_args = tool_call.get("arguments", {})
            
            if on_tool_start:
                await on_tool_start(tool_name, tool_args)
            
            # Execute tool
            tool_result = await self.tools.execute(tool_name, **tool_args)
            
            if on_tool_end:
                await on_tool_end(tool_name, str(tool_result), tool_result.success)
            
            self.tools_used.append(tool_name)
            
            # Add tool result to history and get final response
            self.history.append(Message(role="assistant", content=content))
            self.history.append(Message(
                role="user", 
                content=f"Tool result:\n{tool_result.output}\n\nNow answer the user's original question using this information."
            ))
            
            # Get final response
            final_response = await self.llm.chat(
                messages=self.history,
                system=full_system
            )
            
            # Stream the final response
            words = final_response.content.split()
            for i in range(0, len(words), 3):
                chunk = " ".join(words[i:i+3]) + " "
                yield chunk
            
            self.history.append(Message(role="assistant", content=final_response.content))
        else:
            # Regular response - stream it
            words = content.split()
            for i in range(0, len(words), 3):
                chunk = " ".join(words[i:i+3]) + " "
                yield chunk
            
            self.history.append(Message(role="assistant", content=content))
        
        self.total_tokens += 1
    
    def _get_tools_info(self) -> str:
        """Get formatted tools information"""
        return """Available tools (respond with JSON to use):
- get_weather(city: string) - Get weather for a city
- define_word(word: string) - Define a word
- get_stock_price(symbol: string) - Get stock price (e.g., AAPL, TSLA)
- nasa_picture_of_day() - Get NASA picture of the day
- generate_qr_code(text: string) - Generate a QR code
- exchange_rate(from_currency: string, to_currency: string) - Get exchange rate
- ip_info(ip: string) - Get IP info (empty for your own IP)
- get_joke() - Get a random joke

Example tool call: {"name": "get_weather", "arguments": {"city": "London"}}"""
    
    def _parse_tool_call(self, content: str) -> Optional[Dict]:
        """Parse a tool call from the response"""
        content = content.strip()
        
        # Try to parse as JSON
        try:
            # Handle cases where model wraps JSON in text
            if '{' in content and '}' in content:
                start = content.index('{')
                end = content.rindex('}') + 1
                json_str = content[start:end]
                data = json.loads(json_str)
                
                if "name" in data:
                    return data
        except json.JSONDecodeError:
            pass
        
        return None
    
    async def process_message(
        self,
        user_message: str,
        on_tool_start: Callable = None,
        on_tool_end: Callable = None,
        context: str = ""
    ) -> str:
        """Process a message and return full response"""
        
        full_response = ""
        async for chunk in self.process_message_stream(
            user_message, on_tool_start, on_tool_end, context
        ):
            full_response += chunk
        
        return full_response.strip()
    
    def clear_history(self):
        """Clear conversation history"""
        self.history.clear()
        self.total_tokens = 0
        self.tools_used.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get agent statistics"""
        return {
            "messages": len(self.history),
            "tools_used": list(set(self.tools_used)),
            "total_tool_calls": len(self.tools_used)
        }
