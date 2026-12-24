"""Speech to text (Whisper) and text to speech (Kokoro, or a cloud voice)."""

import asyncio
import logging
import time
from typing import Any, Dict

import aiohttp

from ai.base import RetriesLocal, ServiceUnavailable, _running_average
from ai.local_models import LocalEars, LocalVoice, try_load
from config import settings

logger = logging.getLogger(__name__)


class WhisperService(RetriesLocal):
    """Whisper speech recognition: the OpenAI API with a key, else the local model"""
    
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.api_url = "https://api.openai.com/v1/audio/transcriptions"
        self.local = LocalEars()
        self.is_initialized = False
        self.stats = {
            "total_transcriptions": 0,
            "average_response_time": 0.0
        }
    
    async def initialize(self):
        if not self.api_key:
            self.is_initialized = await try_load(self.local, "Speech recognition")
        else:
            self.is_initialized = True
            logger.info("Whisper API initialized")
    
    async def transcribe(
        self, audio_data: bytes, filename: str = "audio.wav", content_type: str = "audio/wav"
    ) -> str:
        """Transcribe audio. The filename extension tells Whisper the format."""
        if not await self.ready():
            raise ServiceUnavailable("Speech transcription is not configured")
        started = time.time()
        if not self.api_key:
            try:
                text = await asyncio.to_thread(self.local.transcribe, audio_data)
            except Exception as e:
                logger.warning(f"Audio could not be read: {type(e).__name__}")
                raise ServiceUnavailable("The recording could not be read") from None
            elapsed = time.time() - started
            _running_average(self.stats, "average_response_time", "total_transcriptions", elapsed)
            logger.info(f"Speech recognised in {elapsed:.2f}s")
            return text
        form = aiohttp.FormData()
        form.add_field("file", audio_data, filename=filename, content_type=content_type)
        form.add_field("model", "whisper-1")
        form.add_field("language", "en")
        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.api_url,
                data=form,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=aiohttp.ClientTimeout(total=60)
            ) as response:
                if response.status != 200:
                    logger.error(f"Whisper error {response.status}: {await response.text()}")
                    raise ServiceUnavailable(f"Whisper API error: {response.status}")
                text = (await response.json()).get("text", "")
        elapsed = time.time() - started
        _running_average(self.stats, "average_response_time", "total_transcriptions", elapsed)
        logger.info(f"Whisper: {elapsed:.2f}s")
        return text

    async def check_health(self) -> bool:
        return await self.ready()
    
    async def get_stats(self) -> Dict[str, Any]:
        return {"is_initialized": self.is_initialized, **self.stats}


class ElevenLabsService(RetriesLocal):
    """The spoken voice: ElevenLabs with a key, else the local voice"""
    
    def __init__(self):
        self.api_key = settings.ELEVENLABS_API_KEY
        self.api_url = "https://api.elevenlabs.io/v1/text-to-speech"
        self.local = LocalVoice()
        self.voice_id = settings.ELEVENLABS_VOICE_ID or "pNInz6obpgDQGcFmaJgB"
        self.is_initialized = False
        self.stats = {
            "total_conversions": 0,
            "total_characters": 0,
            "average_response_time": 0.0
        }
    
    async def initialize(self):
        if not self.api_key:
            self.is_initialized = await try_load(self.local, "Voice")
        else:
            self.is_initialized = True
            logger.info("ElevenLabs API initialized")
    
    async def text_to_speech(self, text: str) -> bytes:
        if not await self.ready():
            raise ServiceUnavailable("Text-to-speech is not configured")
        started = time.time()
        if not self.api_key:
            audio = await asyncio.to_thread(self.local.speak, text)
            elapsed = time.time() - started
            self.stats["total_characters"] += len(text)
            _running_average(self.stats, "average_response_time", "total_conversions", elapsed)
            logger.info(f"Spoken in {elapsed:.2f}s ({len(audio)} bytes)")
            return audio
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.api_url}/{self.voice_id}",
                json={
                    "text": text,
                    "model_id": settings.ELEVENLABS_MODEL_ID,
                    "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}
                },
                headers={"xi-api-key": self.api_key},
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status != 200:
                    logger.error(f"ElevenLabs error {response.status}: {await response.text()}")
                    raise ServiceUnavailable(f"ElevenLabs API error: {response.status}")
                audio = await response.read()
        if not audio:
            raise ServiceUnavailable("ElevenLabs returned no audio")
        self.stats["total_characters"] += len(text)
        elapsed = time.time() - started
        _running_average(self.stats, "average_response_time", "total_conversions", elapsed)
        logger.info(f"ElevenLabs: {elapsed:.2f}s ({len(audio)} bytes)")
        return audio

    async def check_health(self) -> bool:
        return await self.ready()
    
    async def get_stats(self) -> Dict[str, Any]:
        return {"is_initialized": self.is_initialized, **self.stats}
