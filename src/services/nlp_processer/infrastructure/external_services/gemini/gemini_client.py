from google import genai
from google.genai import types

from src.services.nlp_processer.domain.entities.gemini_config import GeminiConfig, NlpProcesserGenerateConfig


class GeminiClient:
    def __init__(self, gemini_config: GeminiConfig) -> None:
        self.client = genai.Client(api_key=gemini_config.api_key)
        self.model = gemini_config.model

    def nlp_process(self, generate_config: NlpProcesserGenerateConfig) -> types.GenerateContentResponse:
        return self.client.models.generate_content(
            model=self.model,
            contents=generate_config.content,
            config=generate_config.config,
        )
