from openai import AsyncOpenAI
from loguru import logger
import os

from src.scan_assistant.core.config import cfg

class OpenAIAPI:
    def __init__(self):
        self.__client = AsyncOpenAI(api_key=cfg.openai_api_key or os.getenv("OPENAI_API_KEY"))

    async def speech_to_text_api(self, audio_file: str):
        # Scan assistant uses text, but if this is needed to initialize the handler...
        # ScanAssistantHandler takes openai_api as arg.
        with open(audio_file, "rb") as f:
            transcription = await self.__client.audio.transcriptions.create(
                model="gpt-4o-mini-transcribe", file=f
            )

        return transcription.text
