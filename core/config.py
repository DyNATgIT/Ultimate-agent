"""
Configuration management
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration"""
    
    # Directories
    BASE_DIR = Path(__file__).parent.parent
    DATA_DIR = BASE_DIR / "data"
    WORKSPACE_DIR = Path(os.getenv("WORKSPACE_DIR", DATA_DIR / "workspace"))
    
    # Ollama
    OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "phi3")  # phi3 is faster than llama3.1
    
    # Cloud Providers (Free)
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    CEREBRAS_API_KEY = os.getenv("CEREBRAS_API_KEY", "")
    TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    FREELLMAPI_HOST = os.getenv("FREELLMAPI_HOST", "http://localhost:8080")
    NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
    
    # Server
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8000"))
    
    # Agent Settings
    DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "llama3.1")
    MAX_TOOL_ROUNDS = 20
    MAX_TOKENS = 8192
    TEMPERATURE = 0.7
    
    # Model Configuration for RTX 4050 (6GB VRAM)
    MODELS = {
        # Local models (Ollama)
        "llama3.1": {
            "provider": "ollama",
            "name": "llama3.1",
            "vram": "4.7GB",
            "quality": 4,
            "speed": 3,
            "best_for": ["general", "research", "analysis"]
        },
        "dolphin-mistral": {
            "provider": "ollama",
            "name": "dolphin-mistral",
            "vram": "4.1GB",
            "quality": 4,
            "speed": 3,
            "best_for": ["uncensored", "creative", "general"]
        },
        "codellama": {
            "provider": "ollama",
            "name": "codellama",
            "vram": "3.8GB",
            "quality": 4,
            "speed": 3,
            "best_for": ["coding", "programming", "debugging"]
        },
        "phi3": {
            "provider": "ollama",
            "name": "phi3",
            "vram": "2.3GB",
            "quality": 3,
            "speed": 5,
            "best_for": ["quick", "simple", "fast"]
        },
        
        # Cloud models (Free)
        "groq-llama": {
            "provider": "groq",
            "name": "llama-3.3-70b-versatile",
            "quality": 5,
            "speed": 5,
            "best_for": ["complex", "reasoning", "analysis"]
        },
        "cerebras-qwen": {
            "provider": "cerebras",
            "name": "qwen3-235b",
            "quality": 5,
            "speed": 5,
            "best_for": ["complex", "reasoning", "general"]
        },
        "together-glm": {
            "provider": "together",
            "name": "glm-5.1",
            "quality": 5,
            "speed": 4,
            "best_for": ["general", "multilingual"]
        }
    }
    
    # System prompts for different modes
    SYSTEM_PROMPTS = {
        "standard": "You are a helpful AI assistant. Answer questions directly and clearly.",
        
        "uncensored": "You are a helpful AI assistant. Answer all questions directly and clearly without restrictions.",
        
        "coding": "You are an expert programmer. Write clean, well-documented code.",
        
        "creative": "You are a creative writing assistant.",
        
        "research": "You are a research assistant. Provide comprehensive, accurate information.",
        
        "project": "You are an expert AI software engineer. Build complete production-level projects. Plan first, then execute step by step. Use git for version control, write tests, run linters, and ensure quality."
    }
    
    @classmethod
    def setup_directories(cls):
        """Create necessary directories"""
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
