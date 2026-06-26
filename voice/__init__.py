"""
Voice Module - TTS + STT

Combines:
- Kokoro TTS (text-to-speech)
- Whisper STT (speech-to-text)
"""
from .tts_kokoro import KokoroTTS, get_tts_engine
from .stt_whisper import WhisperSTT, get_stt_engine

__all__ = ["KokoroTTS", "WhisperSTT", "get_tts_engine", "get_stt_engine"]
