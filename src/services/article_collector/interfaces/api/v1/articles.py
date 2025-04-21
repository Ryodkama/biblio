import logging

from fastapi import APIRouter, Body, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.article_collector.application.v1.services.rss_fetcher import RSSFetcher
from src.services.article_collector.config import ArticleServiceConfig
from src.services.article_collector.domain.entities.rss import ProcessStatus, RSSArticle, RSSConfig
from src.services.article_collector.infrastructure.database.db import get_session
from src.services.article_collector.infrastructure.repositories.article_repository import ArticleRepository
from src.services.article_collector.server import ArticleCollectorService

# 公開APIルーター
public_router = APIRouter()

logger = logging.getLogger(__name__)

# 依存関係関数
def get_article_config() -> ArticleServiceConfig:
    """記事サービスの設定を取得する"""
    return ArticleCollectorService.get_service_config()

def get_db_session() -> AsyncSession:
    """データベースセッションを取得する"""
    return get_session()

# 各エンドポイントでセッションを使用する例
@public_router.get("/article/{article_id}")
async def get_article(
    article_id: int,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """特定の記事を取得する"""
    repository = ArticleRepository(session)
    article = await repository.find_by_id(article_id)
    return {"id": article_id, "title": request.app.state.config, "article": article}


class FetchRSSRequest(BaseModel):
    """RSS取得リクエスト"""

    config: RSSConfig

class FetchRSSResponse(BaseModel):
    """RSS取得レスポンス"""

    notifier_name: str
    processed_feeds: dict[str, ProcessStatus]
    total_new_articles: int
    articles: list[RSSArticle]

# 同期的にRSS取得を実行するエンドポイント
@public_router.post("/fetch-rss-sync", response_model=FetchRSSResponse)
def fetch_rss(
    config: RSSConfig = Body(...),
) -> FetchRSSResponse:
    """
    指定されたRSS設定で記事を同期的に取得します。

    取得した記事のリストを直接返します (データベースには保存しません)。
    """
    fetcher = RSSFetcher(days_threshold=config.days_threshold)

    try:
        # RSS記事を取得
        rss_result = fetcher.fetch_rss_feeds(config)
        logger.info("同期的なRSSフィード取得完了。取得記事数: %d", len(rss_result.articles))

    except Exception as e:
        logger.exception("同期的なRSSフィード取得中にエラー発生")
        raise HTTPException(
            status_code=500,
            detail="RSS取得中にエラーが発生しました",
        ) from e
    else:
        return rss_result
