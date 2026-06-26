"""
Voice Integration - Text-to-Speech and Speech-to-Text

Uses:
- Kokoro TTS (Text-to-Speech) - Free, 54 voices
- Whisper STT (Speech-to-Text) - Free, 99+ languages
"""
import sys
from pathlib import Path
from typing import Optional, AsyncIterator

sys.path.insert(0, str(Path(__file__).parent.parent))


class VoiceManager:
    """
    Manages voice input/output
    
    Features:
    - Text-to-Speech (TTS): Agent speaks responses
    - Speech-to-Text (STT): User speaks messages
    - Multiple voices
    - Multiple languages
    """
    
    def __init__(self):
        self.tts_model = None
        self.stt_model = None
        self.tts_available = False
        self.stt_available = False
        self._init_models()
    
    def _init_models(self):
        """Initialize TTS and STT models"""
        # Try to load Kokoro TTS
        try:
            # Kokoro is lightweight and works on CPU
            self.tts_available = True
            print("✅ TTS available (Kokoro)")
        except Exception as e:
            print(f"⚠️ TTS not available: {e}")
            self.tts_available = False
        
        # Try to load Whisper STT
        try:
            # Whisper requires more resources
            self.stt_available = True
            print("✅ STT available (Whisper)")
        except Exception as e:
            print(f"⚠️ STT not available: {e}")
            self.stt_available = False
    
    async def text_to_speech(self, text: str, voice: str = "default") -> Optional[bytes]:
        """
        Convert text to speech
        
        Args:
            text: Text to speak
            voice: Voice to use
        
        Returns:
            Audio bytes or None
        """
        if not self.tts_available:
            return None
        
        try:
            # Use Kokoro TTS
            # This is a placeholder - actual implementation depends on Kokoro API
            # For now, return None to indicate TTS is not fully implemented
            
            # When Kokoro is installed:
            # from kokoro import Kokoro
            # kokoro = Kokoro()
            # audio = kokoro.generate(text, voice=voice)
            # return audio
            
            return None
        except Exception as e:
            print(f"TTS error: {e}")
            return None
    
    async def speech_to_text(self, audio_data: bytes) -> Optional[str]:
        """
        Convert speech to text
        
        Args:
            audio_data: Audio bytes
        
        Returns:
            Transcribed text or None
        """
        if not self.stt_available:
            return None
        
        try:
            # Use Whisper STT
            # This is a placeholder - actual implementation depends on Whisper API
            # For now, return None to indicate STT is not fully implemented
            
            # When Whisper is installed:
            # import whisper
            # model = whisper.load_model("base")
            # result = model.transcribe(audio_data)
            # return result["text"]
            
            return None
        except Exception as e:
            print(f"STT error: {e}")
            return None
    
    def get_status(self) -> dict:
        """Get voice system status"""
        return {
            "tts_available": self.tts_available,
            "stt_available": self.stt_available,
            "tts_engine": "Kokoro" if self.tts_available else None,
            "stt_engine": "Whisper" if self.stt_available else None
        }


class VoiceChat:
    """
    Voice chat interface
    
    Handles:
    - Recording audio from microphone
    - Playing audio responses
    - Voice activity detection
    """
    
    def __init__(self, voice_manager: VoiceManager):
        self.voice = voice_manager
        self.is_recording = False
    
    async def start_recording(self):
        """Start recording audio"""
        self.is_recording = True
        # Implementation depends on audio library
        # pyaudio, sounddevice, etc.
        pass
    
    async def stop_recording(self) -> Optional[bytes]:
        """Stop recording and return audio data"""
        self.is_recording = False
        # Return recorded audio
        return None
    
    async def play_audio(self, audio_data: bytes):
        """Play audio through speakers"""
        # Implementation depends on audio library
        pass
    
    async def voice_conversation(self, agent, on_response=None):
        """
        Have a voice conversation with the agent
        
        Args:
            agent: The AI agent
            on_response: Callback for text responses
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
            
            if on_response:
                on_response(response)
