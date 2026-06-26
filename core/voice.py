"""
Voice System - TTS + STT (Inspired by Kokoro TTS & Whisper)

Features:
- Text-to-Speech: Kokoro (54 voices, CPU-capable)
- Speech-to-Text: Whisper (99+ languages)
- Voice cloning (future)
"""
import os
import asyncio
from typing import Optional, AsyncIterator
from pathlib import Path


class VoiceManager:
    """
    Voice system for the agent
    
    Uses:
    - Kokoro TTS for text-to-speech (free, 54 voices)
    - Whisper STT for speech-to-text (free, 99+ languages)
    """
    
    def __init__(self):
        self.tts_model = None
        self.stt_model = None
        self.tts_available = False
        self.stt_available = False
        self.voices = []
        self._init_models()
    
    def _init_models(self):
        """Initialize TTS and STT models"""
        # Try to load Kokoro TTS
        try:
            import kokoro
            self.tts_model = kokoro
            self.tts_available = True
            self.voices = kokoro.list_voices() if hasattr(kokoro, 'list_voices') else []
            print("✅ Kokoro TTS loaded (54 voices)")
        except ImportError:
            print("⚠️ Kokoro TTS not available. Install: pip install kokoro")
        except Exception as e:
            print(f"⚠️ Kokoro TTS error: {e}")
        
        # Try to load Whisper STT
        try:
            import whisper
            self.stt_model = whisper.load_model("base")
            self.stt_available = True
            print("✅ Whisper STT loaded")
        except ImportError:
            print("⚠️ Whisper STT not available. Install: pip install openai-whisper")
        except Exception as e:
            print(f"⚠️ Whisper STT error: {e}")
    
    async def text_to_speech(self, text: str, voice: str = "default") -> Optional[bytes]:
        """
        Convert text to speech using Kokoro
        
        Args:
            text: Text to speak
            voice: Voice to use (54 options)
        
        Returns:
            Audio bytes or None
        """
        if not self.tts_available:
            return None
        
        try:
            # Use Kokoro TTS
            audio = self.tts_model.generate(text, voice=voice)
            return audio
        except Exception as e:
            print(f"TTS error: {e}")
            return None
    
    async def speech_to_text(self, audio_data: bytes) -> Optional[str]:
        """
        Convert speech to text using Whisper
        
        Args:
            audio_data: Audio bytes
        
        Returns:
            Transcribed text or None
        """
        if not self.stt_available:
            return None
        
        try:
            import tempfile
            
            # Save audio to temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                f.write(audio_data)
                temp_path = f.name
            
            # Transcribe
            result = self.stt_model.transcribe(temp_path)
            
            # Clean up
            os.unlink(temp_path)
            
            return result["text"]
        except Exception as e:
            print(f"STT error: {e}")
            return None
    
    def get_voices(self) -> List[str]:
        """Get available voices"""
        return self.voices
    
    def get_status(self) -> Dict[str, Any]:
        """Get voice system status"""
        return {
            "tts_available": self.tts_available,
            "stt_available": self.stt_available,
            "tts_engine": "Kokoro" if self.tts_available else None,
            "stt_engine": "Whisper" if self.stt_available else None,
            "voices": len(self.voices)
        }


class VoiceChat:
    """
    Voice chat interface
    
    Handles:
    - Recording audio
    - Playing audio
    - Voice conversations
    """
    
    def __init__(self, voice_manager: VoiceManager):
        self.voice = voice_manager
        self.is_recording = False
    
    async def start_recording(self):
        """Start recording audio"""
        self.is_recording = True
        # Implementation depends on audio library
        pass
    
    async def stop_recording(self) -> Optional[bytes]:
        """Stop recording and return audio data"""
        self.is_recording = False
        return None
    
    async def play_audio(self, audio_data: bytes):
        """Play audio through speakers"""
        # Implementation depends on audio library
        pass
    
    async def voice_conversation(self, agent):
        """
        Have a voice conversation with the agent
        """
        print("🎤 Voice conversation started")
        print("   Speak to interact, say 'stop' to end")
        
        while True:
            # Record audio
            print("\n🎤 Listening...")
            audio = await self.stop_recording()
            
            if not audio:
                continue
            
            # Convert to text
            text = await self.voice.speech_to_text(audio)
            
            if not text:
                print("❌ Could not understand audio")
                continue
            
            print(f"📝 You said: {text}")
            
            # Check for stop command
            if "stop" in text.lower():
                print("👋 Ending voice conversation")
                break
            
            # Get agent response
            response = await agent.chat(text)
            print(f"🤖 Agent: {response}")
            
            # Speak response
            audio_response = await self.voice.text_to_speech(response)
            if audio_response:
                await self.play_audio(audio_response)
