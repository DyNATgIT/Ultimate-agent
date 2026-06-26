"""
LLM Router - Routes requests to the best available provider
"""
import os
import json
import httpx
from typing import AsyncIterator, Dict, List, Optional, Any
from dataclasses import dataclass, field
from abc import ABC, abstractmethod

from .config import Config


@dataclass
class Message:
    """Chat message"""
    role: str
    content: str
    tool_calls: Optional[List[Dict]] = None


@dataclass
class LLMResponse:
    """LLM response"""
    content: str
    tool_calls: List[Dict] = field(default_factory=list)
    finish_reason: str = "stop"
    model: str = ""
    provider: str = ""


class LLMProvider(ABC):
    """Base class for LLM providers"""
    
    @abstractmethod
    async def chat(self, messages: List[Message], tools: Optional[List[Dict]] = None, system: Optional[str] = None) -> LLMResponse:
        pass
    
    @abstractmethod
    async def chat_stream(self, messages: List[Message], system: Optional[str] = None) -> AsyncIterator[str]:
        pass
    
    @abstractmethod
    async def is_available(self) -> bool:
        pass


class OllamaProvider(LLMProvider):
    """Ollama provider (local)"""
    
    def __init__(self, model: str = "phi3", host: str = "http://localhost:11434"):
        self.model = model
        self.host = host
        self.client = httpx.AsyncClient(timeout=60.0)
    
    async def is_available(self) -> bool:
        try:
            response = await self.client.get(f"{self.host}/api/tags")
            return response.status_code == 200
        except:
            return False
    
    async def chat_stream(self, messages: List[Message], system: Optional[str] = None) -> AsyncIterator[str]:
        """Stream response from Ollama"""
        ollama_messages = []
        
        if system:
            ollama_messages.append({"role": "system", "content": system})
        
        for msg in messages:
            ollama_messages.append({"role": msg.role, "content": msg.content})
        
        payload = {
            "model": self.model,
            "messages": ollama_messages,
            "stream": True,
            "options": {
                "temperature": 0.7,
                "num_predict": 1024,
                "num_ctx": 2048
            }
        }
        
        async with self.client.stream("POST", f"{self.host}/api/chat", json=payload) as response:
            async for line in response.aiter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        if "message" in data and "content" in data["message"]:
                            yield data["message"]["content"]
                        if data.get("done"):
                            break
                    except json.JSONDecodeError:
                        continue
    
    async def chat(self, messages: List[Message], tools: Optional[List[Dict]] = None, system: Optional[str] = None) -> LLMResponse:
        ollama_messages = []
        
        if system:
            ollama_messages.append({"role": "system", "content": system})
        
        for msg in messages:
            ollama_messages.append({"role": msg.role, "content": msg.content})
        
        payload = {
            "model": self.model,
            "messages": ollama_messages,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_predict": 1024,
                "num_ctx": 2048
            }
        }
        
        # Only add tools if provided and properly formatted
        if tools and len(tools) > 0:
            formatted_tools = []
            for t in tools:
                if isinstance(t, dict) and "name" in t:
                    formatted_tools.append({
                        "type": "function",
                        "function": {
                            "name": t.get("name"),
                            "description": t.get("description", ""),
                            "parameters": t.get("parameters", {"type": "object", "properties": {}})
                        }
                    })
            if formatted_tools:
                payload["tools"] = formatted_tools
        
        response = await self.client.post(f"{self.host}/api/chat", json=payload)
        data = response.json()
        
        message = data.get("message", {})
        tool_calls = []
        
        if "tool_calls" in message:
            for tc in message["tool_calls"]:
                tool_calls.append({
                    "id": f"call_{id(tc)}",
                    "function": {
                        "name": tc["function"]["name"],
                        "arguments": json.dumps(tc["function"]["arguments"])
                    }
                })
        
        return LLMResponse(
            content=message.get("content", ""),
            tool_calls=tool_calls,
            finish_reason="stop" if data.get("done") else "length",
            model=self.model,
            provider="ollama"
        )


class OpenAICompatibleProvider(LLMProvider):
    """Provider for OpenAI-compatible APIs"""
    
    def __init__(self, name: str, base_url: str, model: str, api_key: str = ""):
        self.name = name
        self.base_url = base_url
        self.model = model
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=60.0)
    
    async def is_available(self) -> bool:
        if not self.api_key and self.name not in ["freellmapi"]:
            return False
        try:
            headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
            response = await self.client.get(f"{self.base_url}/models", headers=headers)
            return response.status_code == 200
        except:
            return False
    
    async def chat_stream(self, messages: List[Message], system: Optional[str] = None) -> AsyncIterator[str]:
        """Stream response"""
        # For now, use non-streaming and yield chunks
        response = await self.chat(messages, system=system)
        words = response.content.split()
        for i in range(0, len(words), 3):
            yield " ".join(words[i:i+3]) + " "
    
    async def chat(self, messages: List[Message], tools: Optional[List[Dict]] = None, system: Optional[str] = None) -> LLMResponse:
        openai_messages = []
        
        if system:
            openai_messages.append({"role": "system", "content": system})
        
        for msg in messages:
            openai_messages.append({"role": msg.role, "content": msg.content})
        
        payload = {
            "model": self.model,
            "messages": openai_messages,
            "max_tokens": 1024,
            "temperature": 0.7
        }
        
        if tools:
            payload["tools"] = [{"type": "function", "function": t} for t in tools]
        
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        response = await self.client.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=headers
        )
        data = response.json()
        
        choice = data.get("choices", [{}])[0]
        message = choice.get("message", {})
        
        return LLMResponse(
            content=message.get("content", ""),
            tool_calls=message.get("tool_calls", []),
            finish_reason=choice.get("finish_reason", "stop"),
            model=self.model,
            provider=self.name
        )


class LLMRouter:
    """
    Routes LLM requests to the best available provider
    """
    
    def __init__(self):
        self.providers: Dict[str, LLMProvider] = {}
        self.default_provider = None
        self._setup_providers()
    
    def _setup_providers(self):
        """Initialize all available providers"""
        
        # 1. Ollama (Local)
        ollama = OllamaProvider(
            model=Config.OLLAMA_MODEL,
            host=Config.OLLAMA_HOST
        )
        self.providers["ollama"] = ollama
        
        # 2. Groq (Free cloud)
        if Config.GROQ_API_KEY:
            groq = OpenAICompatibleProvider(
                name="groq",
                base_url="https://api.groq.com/openai/v1",
                model="llama-3.3-70b-versatile",
                api_key=Config.GROQ_API_KEY
            )
            self.providers["groq"] = groq
        
        # 3. Cerebras (Free cloud)
        if Config.CEREBRAS_API_KEY:
            cerebras = OpenAICompatibleProvider(
                name="cerebras",
                base_url="https://api.cerebras.ai/v1",
                model="llama-3.3-70b",  # Fixed model name
                api_key=Config.CEREBRAS_API_KEY
            )
            self.providers["cerebras"] = cerebras
        
        # 4. Together.ai (Free cloud)
        if Config.TOGETHER_API_KEY:
            together = OpenAICompatibleProvider(
                name="together",
                base_url="https://api.together.xyz/v1",
                model="meta-llama/Llama-3.3-70B-Instruct-Turbo",
                api_key=Config.TOGETHER_API_KEY
            )
            self.providers["together"] = together
        
        # 5. OpenRouter (Free cloud)
        if Config.OPENROUTER_API_KEY:
            openrouter = OpenAICompatibleProvider(
                name="openrouter",
                base_url="https://openrouter.ai/api/v1",
                model="meta-llama/llama-3.3-70b-instruct:free",
                api_key=Config.OPENROUTER_API_KEY
            )
            self.providers["openrouter"] = openrouter
        
        # 6. NVIDIA NIM (Free, works!)
        nvidia_key = Config.NVIDIA_API_KEY or "nvapi-placeholder"
        nvidia = OpenAICompatibleProvider(
            name="nvidia",
            base_url="https://integrate.api.nvidia.com/v1",
            model="meta/llama-3.3-70b-instruct",
            api_key=nvidia_key
        )
        self.providers["nvidia"] = nvidia
        
        # Set default - use NVIDIA if available, otherwise Ollama
        self.default_provider = "ollama"
    
    async def get_available_providers(self) -> List[str]:
        """Get list of available providers"""
        available = []
        for name, provider in self.providers.items():
            if await provider.is_available():
                available.append(name)
        return available
    
    async def select_provider(self, task_type: str = "general", preferred: str = None) -> str:
        """Select best provider for task"""
        if preferred and preferred in self.providers:
            if await self.providers[preferred].is_available():
                return preferred
        
        provider_order = ["ollama", "groq", "cerebras", "together", "openrouter"]
        
        for provider_name in provider_order:
            if provider_name in self.providers:
                if await self.providers[provider_name].is_available():
                    return provider_name
        
        return self.default_provider
    
    async def chat(
        self,
        messages: List[Message],
        tools: Optional[List[Dict]] = None,
        system: Optional[str] = None,
        provider: str = None,
        task_type: str = "general"
    ) -> LLMResponse:
        """Send chat request to best available provider"""
        
        provider_name = await self.select_provider(task_type, provider)
        selected_provider = self.providers[provider_name]
        
        try:
            response = await selected_provider.chat(messages, tools, system)
            return response
        except Exception as e:
            # Fallback
            for name, p in self.providers.items():
                if name != provider_name:
                    try:
                        if await p.is_available():
                            return await p.chat(messages, tools, system)
                    except:
                        continue
            raise e
    
    async def chat_stream(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        provider: str = None
    ) -> AsyncIterator[str]:
        """Stream chat response"""
        provider_name = await self.select_provider("general", provider)
        selected_provider = self.providers[provider_name]
        
        async for chunk in selected_provider.chat_stream(messages, system):
            yield chunk
    
    def get_status(self) -> Dict[str, Any]:
        """Get provider status"""
        return {
            "providers": list(self.providers.keys()),
            "default": self.default_provider,
            "current_model": Config.OLLAMA_MODEL
        }
