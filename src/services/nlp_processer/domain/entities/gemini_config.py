from pydantic import BaseModel


class GeminiConfig(BaseModel):
    api_key: str
    model: str


class NlpProcesserGenerateConfig(BaseModel):
    content: str
    config: dict


class NlpProcesserResponseSchema(BaseModel):
    summary: str
    tags: list[str]
