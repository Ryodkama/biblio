import logging
from typing import Annotated

from fastapi import APIRouter, Body, Request
from pydantic import BaseModel

from src.services.nlp_processer.application.v1.services.nlp_process import NlpProcessService, UrlScraper
from src.services.nlp_processer.domain.entities.article import Article
from src.services.nlp_processer.domain.entities.gemini_config import GeminiConfig, NlpProcesserResponseSchema

# 公開APIルーター
public_router = APIRouter()

logger = logging.getLogger(__name__)


class ProcesserArticleRequest(BaseModel):
    url: str


class ProcesserArticleResponse(BaseModel):
    summary: str
    tags: list[str]
    content: Article


@public_router.post("/process_article")
async def process_article(
    request: Request,
    article_url: Annotated[ProcesserArticleRequest, Body(...)],
) -> NlpProcesserResponseSchema:
    """特定の記事を取得する"""
    article_content = UrlScraper(url=article_url.url).extract_title_and_content()
    gemini_config = GeminiConfig(
        api_key=request.app.state.config["nlp_processer"].gemini_api_key,
        model=request.app.state.config["nlp_processer"].model,
    )
    summary_and_tags = NlpProcessService(gemini_config).process_article(article_content)
    return NlpProcesserResponseSchema(
        summary=summary_and_tags.summary,
        tags=summary_and_tags.tags,
    )
