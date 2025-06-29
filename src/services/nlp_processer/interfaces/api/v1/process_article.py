import logging
from typing import Annotated

from fastapi import APIRouter, Body, Request
from pydantic import BaseModel

from src.services.nlp_processer.application.v1.services.nlp_process import NlpProcessService, UrlScraper
from src.services.nlp_processer.domain.entities.article import Article
from src.services.nlp_processer.domain.entities.gemini_config import GeminiConfig, NlpProcesserResponseSchema
from src.services.nlp_processer.infrastructure.cache.cache_service import CacheService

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
    try:
        # キャッシュサービスを初期化
        cache_service = CacheService()

        # URLからコンテンツを取得(キャッシュ機能付き)
        url_scraper = UrlScraper(url=article_url.url, cache_service=cache_service)
        article_content = url_scraper.extract_title_and_content()

        # Gemini設定を構築
        gemini_config = GeminiConfig(
            api_key=request.app.state.config["nlp_processer"].gemini_api_key,
            model=request.app.state.config["nlp_processer"].model,
        )

        # NLP処理を実行(キャッシュ機能付き)
        nlp_service = NlpProcessService(gemini_config, cache_service=cache_service)
        summary_and_tags = nlp_service.process_article(article_content)

        return NlpProcesserResponseSchema(
            summary=summary_and_tags.summary,
            tags=summary_and_tags.tags,
        )
    except Exception:
        logger.exception("Error processing article URL %s", article_url.url)
        raise


@public_router.get("/cache/stats")
async def get_cache_stats(
    include_contents: bool = False,
    limit: int = 5,
) -> dict:
    """
    キャッシュの統計情報を取得する

    Args:
        include_contents: キャッシュの実際の内容も含めるかどうか
        limit: 表示するキャッシュエントリの最大数(include_contents=Trueの場合のみ有効)

    """
    cache_service = CacheService()
    return cache_service.get_cache_stats(include_contents=include_contents, content_limit=limit)


@public_router.get("/cache/contents")
async def get_cache_contents(limit: int = 10) -> dict:
    """
    キャッシュの実際の内容を取得する

    Args:
        limit: 表示するキャッシュエントリの最大数

    """
    cache_service = CacheService()
    return cache_service.get_cache_contents(limit=limit)


@public_router.delete("/cache/clear")
async def clear_cache(pattern: str | None = None) -> dict:
    """キャッシュをクリアする"""
    cache_service = CacheService()
    deleted_count = cache_service.clear_cache(pattern)
    return {"deleted_entries": deleted_count, "pattern": pattern or "all NLP caches"}
