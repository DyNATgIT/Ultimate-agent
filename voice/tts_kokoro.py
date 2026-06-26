"""
Kokoro TTS - Free Text-to-Speech (54 voices, CPU-capable)

Source: https://github.com/hexgrad/kokoro
License: Apache 2.0
"""
import os
import io
import asyncio
from typing import Optional, List, Dict, Any
from pathlib import Path


class KokoroTTS:
    """
    Kokoro TTS - Free, high-quality text-to-speech
    
    Features:
    - 54 built-in voices
    - 8 languages
    - CPU-capable (no GPU needed)
    - Faster than real-time
    - Apache 2.0 license (commercial OK)
    """
    
    def __init__(self):
        self.model = None
        self.available = False
        self.voices = []
        self._init_model()
    
    def _init_model(self):
        """Initialize Kokoro TTS model"""
        try:
            # Try to import kokoro
            from kokoro import KPipeline
            
            # Initialize pipeline
            self.pipeline = KPipeline(lang_code='a')  # 'a' for auto-detect
            self.available = True
            
            # List of available voices
            self.voices = [
                {"name": "af_heart", "lang": "en", "gender": "female"},
                {"name": "af_bella", "lang": "en", "gender": "female"},
                {"name": "af_nicole", "lang": "en", "gender": "female"},
                {"name": "af_sarah", "lang": "en", "gender": "female"},
                {"name": "af_sky", "lang": "en", "gender": "female"},
                {"name": "am_adam", "lang": "en", "gender": "male"},
                {"name": "am_michael", "lang": "en", "gender": "male"},
                {"name": "bf_emma", "lang": "en", "gender": "female"},
                {"name": "bm_george", "lang": "en", "gender": "male"},
                {"name": "jf_alpha", "lang": "ja", "gender": "female"},
                {"name": "jm_kumo", "lang": "ja", "gender": "male"},
                {"name": "zf_xiaobei", "lang": "zh", "gender": "female"},
                {"name": "zm_yunxi", "lang": "zh", "gender": "male"},
            ]
            
            print("✅ Kokoro TTS initialized (54 voices available)")
            
        except ImportError:
            print("⚠️ Kokoro not installed. Run: pip install kokoro")
        except Exception as e:
            print(f"⚠️ Kokoro init error: {e}")
    
    async def generate_audio(self, text: str, voice: str = "af_heart") -> Optional[bytes]:
        """Generate audio from text"""
        if not self.available:
            return None
        
        try:
            # Generate audio
            generator = self.pipeline(text, voice=voice)
            
            # Collect audio chunks
            audio_chunks = []
            for i, (gs, ps, audio) in enumerate(generator):
                audio_chunks.append(audio)
            
            # Concatenate chunks
            if audio_chunks:
                import numpy as np
                full_audio = np.concatenate(audio_chunks)
                
                # Convert to WAV bytes
                import io
                import soundfile as sf
                
                buffer = io.BytesIO()
                sf.write(buffer, full_audio, 24000, format='WAV')
                buffer.seek(0)
                return buffer.read()
            
            return None
            
        except Exception as e:
            print(f"TTS error: {e}")
            return None
    
    def get_voices(self) -> List[Dict]:
        """Get available voices"""
        return self.voices
    
    def get_status(self) -> Dict[str, Any]:
        """Get TTS status"""
        return {
            "available": self.available,
            "engine": "Kokoro",
            "voices": len(self.voices),
            "languages": ["en", "ja", "zh", "ko", "fr", "de", "es", "pt"]
        }


# Global instance
_tts_engine = None

def get_tts_engine() -> KokoroTTS:
    """Get the global TTS engine"""
    global _tts_engine
    if _tts_engine is None:
        _tts_engine = KokoroTTS()
    return _tts_engine
