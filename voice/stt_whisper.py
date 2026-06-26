"""
Whisper STT - Free Speech-to-Text (99+ languages)

Source: https://github.com/openai/whisper
License: MIT
"""
import os
import tempfile
import asyncio
from typing import Optional, Dict, Any


class WhisperSTT:
    """
    Whisper STT - Free, high-quality speech-to-text
    
    Features:
    - 99+ languages
    - High accuracy
    - Multiple model sizes
    - MIT license
    """
    
    def __init__(self, model_size: str = "base"):
        """
        Initialize Whisper STT
        
        Args:
            model_size: "tiny", "base", "small", "medium", "large"
                       - tiny: fastest, least accurate
                       - base: good balance (default)
                       - small: better accuracy
                       - medium: high accuracy
                       - large: best accuracy, slowest
        """
        self.model = None
        self.model_size = model_size
        self.available = False
        self._init_model()
    
    def _init_model(self):
        """Initialize Whisper model"""
        try:
            import whisper
            
            print(f"Loading Whisper model ({self.model_size})...")
            self.model = whisper.load_model(self.model_size)
            self.available = True
            
            print(f"✅ Whisper STT initialized ({self.model_size} model)")
            
        except ImportError:
            print("⚠️ Whisper not installed. Run: pip install openai-whisper")
        except Exception as e:
            print(f"⚠️ Whisper init error: {e}")
    
    async def transcribe(self, audio_path: str) -> Optional[str]:
        """Transcribe audio file to text"""
        if not self.available:
            return None
        
        try:
            # Run transcription
            result = self.model.transcribe(audio_path)
            return result["text"]
            
        except Exception as e:
            print(f"STT error: {e}")
            return None
    
    async def transcribe_bytes(self, audio_bytes: bytes) -> Optional[str]:
        """Transcribe audio bytes to text"""
        if not self.available:
            return None
        
        try:
            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                f.write(audio_bytes)
                temp_path = f.name
            
            # Transcribe
            result = await self.transcribe(temp_path)
            
            # Clean up
            os.unlink(temp_path)
            
            return result
            
        except Exception as e:
            print(f"STT error: {e}")
            return None
    
    def get_supported_languages(self) -> list:
        """Get list of supported languages"""
        return [
            "en", "zh", "de", "es", "ru", "ko", "fr", "ja", "pt", "tr",
            "pl", "ca", "nl", "ar", "sv", "it", "id", "hi", "fi", "vi",
            "he", "uk", "el", "ms", "cs", "ro", "da", "hu", "ta", "no",
            "th", "ur", "hr", "bg", "lt", "la", "mi", "ml", "cy", "sk",
            "te", "fa", "lv", "bn", "sr", "az", "sl", "kn", "et", "mk",
            "br", "eu", "is", "hy", "ne", "mn", "bs", "kk", "sq", "sw",
            "gl", "mr", "pa", "si", "km", "sn", "yo", "so", "af", "oc",
            "ka", "be", "tg", "sd", "gu", "am", "yi", "lo", "uz", "fo",
            "ht", "ps", "tk", "nn", "mt", "sa", "lb", "my", "bo", "tl",
            "mg", "as", "tt", "haw", "ln", "ha", "ba", "jw", "su"
        ]
    
    def get_status(self) -> Dict[str, Any]:
        """Get STT status"""
        return {
            "available": self.available,
            "engine": "Whisper",
            "model_size": self.model_size,
            "languages": len(self.get_supported_languages())
        }


# Global instance
_stt_engine = None

def get_stt_engine(model_size: str = "base") -> WhisperSTT:
    """Get the global STT engine"""
    global _stt_engine
    if _stt_engine is None:
        _stt_engine = WhisperSTT(model_size)
    return _stt_engine
