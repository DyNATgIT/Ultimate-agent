"""
FreeLLM - Stack multiple free LLM providers (Inspired by FreeLLMAPI)

Providers:
- NVIDIA NIM: Unlimited, no key
- Cerebras: 1M tokens/day
- Groq: ~1000/day
- Together.ai: ~110/day
- OpenRouter: 20+ free models
- Ollama: Local, unlimited
"""
import os
import asyncio
from typing import AsyncIterator, Dict, List, Optional, Any
from dataclasses import dataclass
import httpx


@dataclass
class FreeProvider:
    """Configuration for a free LLM provider"""
    name: str
    base_url: str
    model: str
    api_key: str = ""
    priority: int = 1
    daily_limit: str = "unlimited"
    sign_up_required: bool = False


# Free provider configurations
FREE_PROVIDERS = {
    "nvidia": FreeProvider(
        name="nvidia",
        base_url="https://integrate.api.nvidia.com/v1",
        model="meta/llama-3.3-70b-instruct",
        priority=1,
        daily_limit="unlimited",
        sign_up_required=False
    ),
    "cerebras": FreeProvider(
        name="cerebras",
        base_url="https://api.cerebras.ai/v1",
        model="llama-3.3-70b",
        priority=2,
        daily_limit="1M tokens/day",
        sign_up_required=True
    ),
    "groq": FreeProvider(
        name="groq",
        base_url="https://api.groq.com/openai/v1",
        model="llama-3.3-70b-versatile",
        priority=3,
        daily_limit="~1000/day",
        sign_up_required=True
    ),
    "together": FreeProvider(
        name="together",
        base_url="https://api.together.xyz/v1",
        model="meta-llama/Llama-3.3-70B-Instruct-Turbo",
        priority=4,
        daily_limit="~110/day",
        sign_up_required=True
    ),
    "openrouter": FreeProvider(
        name="openrouter",
        base_url="https://openrouter.ai/api/v1",
        model="meta-llama/llama-3.3-70b-instruct:free",
        priority=5,
        daily_limit="varies",
        sign_up_required=True
    ),
    "ollama": FreeProvider(
        name="ollama",
        base_url="http://localhost:11434/v1",
        model="llama3.1",
        priority=6,
        daily_limit="unlimited",
        sign_up_required=False
    )
}


class FreeLLMRouter:
    """
    Routes requests to free LLM providers with automatic failover
    
    Inspired by FreeLLMAPI and AI Wanderer
    """
    
    def __init__(self):
        self.providers: Dict[str, FreeProvider] = {}
        self.client = httpx.AsyncClient(timeout=60.0)
        self._load_providers()
        self._usage: Dict[str, int] = {}
    
    def _load_providers(self):
        """Load providers based on available API keys"""
        # Always add NVIDIA (no key needed)
        self.providers["nvidia"] = FREE_PROVIDERS["nvidia"]
        
        # Always add Ollama (local)
        self.providers["ollama"] = FREE_PROVIDERS["ollama"]
        
        # Add others if keys are available
        if os.getenv("CEREBRAS_API_KEY"):
            p = FREE_PROVIDERS["cerebras"]
            p.api_key = os.getenv("CEREBRAS_API_KEY")
            self.providers["cerebras"] = p
        
        if os.getenv("GROQ_API_KEY"):
            p = FREE_PROVIDERS["groq"]
            p.api_key = os.getenv("GROQ_API_KEY")
            self.providers["groq"] = p
        
        if os.getenv("TOGETHER_API_KEY"):
            p = FREE_PROVIDERS["together"]
            p.api_key = os.getenv("TOGETHER_API_KEY")
            self.providers["together"] = p
        
        if os.getenv("OPENROUTER_API_KEY"):
            p = FREE_PROVIDERS["openrouter"]
            p.api_key = os.getenv("OPENROUTER_API_KEY")
            self.providers["openrouter"] = p
    
    async def chat(
        self,
        messages: List[Dict],
        system: str = None,
        preferred_provider: str = None
    ) -> str:
        """Send chat request with automatic failover"""
        
        # Build request
        openai_messages = []
        if system:
            openai_messages.append({"role": "system", "content": system})
        openai_messages.extend(messages)
        
        # Try providers in priority order
        provider_order = self._get_provider_order(preferred_provider)
        
        for provider_name in provider_order:
            provider = self.providers.get(provider_name)
            if not provider:
                continue
            
            try:
                response = await self._call_provider(provider, openai_messages)
                
                # Track usage
                self._usage[provider_name] = self._usage.get(provider_name, 0) + 1
                
                return response
                
            except Exception as e:
                print(f"Provider {provider_name} failed: {e}")
                continue
        
        raise Exception("All providers failed")
    
    async def _call_provider(self, provider: FreeProvider, messages: List[Dict]) -> str:
        """Call a specific provider"""
        headers = {"Content-Type": "application/json"}
        if provider.api_key:
            headers["Authorization"] = f"Bearer {provider.api_key}"
        
        payload = {
            "model": provider.model,
            "messages": messages,
            "max_tokens": 1024,
            "temperature": 0.7
        }
        
        response = await self.client.post(
            f"{provider.base_url}/chat/completions",
            json=payload,
            headers=headers
        )
        
        if response.status_code != 200:
            raise Exception(f"API error: {response.status_code}")
        
        data = response.json()
        return data["choices"][0]["message"]["content"]
    
    def _get_provider_order(self, preferred: str = None) -> List[str]:
        """Get providers in priority order"""
        if preferred and preferred in self.providers:
            # Put preferred first
            others = [p for p in self.providers.keys() if p != preferred]
            return [preferred] + others
        
        # Sort by priority
        return sorted(
            self.providers.keys(),
            key=lambda x: self.providers[x].priority
        )
    
    def get_status(self) -> Dict[str, Any]:
        """Get provider status"""
        return {
            "providers": list(self.providers.keys()),
            "usage": self._usage,
            "total_providers": len(self.providers)
        }
    
    def get_provider_info(self) -> List[Dict]:
        """Get info about all providers"""
        return [
            {
                "name": p.name,
                "model": p.model,
                "limit": p.daily_limit,
                "sign_up": p.sign_up_required,
                "usage": self._usage.get(p.name, 0)
            }
            for p in self.providers.values()
        ]
