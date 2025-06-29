import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.article_collector.application.v1.services.article_service import (
    ArticleService,
)
from src.services.article_collector.application.v1.services.rss_fetcher import (
    RSSFetcher,
)
from src.services.article_collector.config import ArticleServiceConfig
from src.services.article_collector.domain.entities.rss import (
    ProcessStatus,
    RSSArticle,
    RSSConfig,
)
from src.services.article_collector.infrastructure.database.db import get_session
from src.services.article_collector.infrastructure.repositories.article_repository import (
    ArticleRepository,
)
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
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """特定の記事を取得する"""
    repository = ArticleRepository(session)
    article = await repository.find_by_id(article_id)
    logger.info("記事取得リクエスト: %s", request.app.state.config["article_collector"])
    return {"id": article_id, "title": request.app.state.config, "article": article}


# 記事一覧を取得するエンドポイント
@public_router.get("/articles")
async def get_article_list(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list:
    """保存された記事の一覧を取得します"""
    repository = ArticleRepository(session)
    articles = await repository.find_all()
    return list(articles)


class FetchRSSRequest(BaseModel):
    """RSS取得リクエスト"""

    config: RSSConfig


class FetchRSSResponse(BaseModel):
    """RSS取得レスポンス"""

    notifier_name: str
    processed_feeds: dict[str, ProcessStatus]
    total_new_articles: int
    articles: list[RSSArticle]


class SourceResponse(BaseModel):
    id: str
    name: str
    url: str


class ArticleResponse(BaseModel):
    id: str
    title: str
    url: str
    published_at: datetime
    source: SourceResponse
    summary: str
    content_preview: str
    created_at: datetime
    articles: list[RSSArticle]


# 同期的にRSS取得を実行するエンドポイント
@public_router.post("/fetch-rss-sync")
async def fetch_rss_sync(
    config: Annotated[RSSConfig, Body(...)],
) -> FetchRSSResponse:
    """
    指定されたRSS設定で記事を同期的に取得します。

    取得した記事のリストを直接返します (データベースには保存しません)。
    """
    fetcher = RSSFetcher(days_threshold=config.days_threshold)

    try:
        # RSS記事を取得
        rss_result = await fetcher.fetch_rss_feeds(config)
        logger.info(
            "同期的なRSSフィード取得完了。取得記事数: %d", len(rss_result.articles),
        )

    except Exception as e:
        logger.exception("同期的なRSSフィード取得中にエラー発生")
        raise HTTPException(
            status_code=500,
            detail="RSS取得中にエラーが発生しました",
        ) from e
    else:
        return rss_result


class FetchResponse(BaseModel):
    message: str


# 手動でRSS取得を実行するエンドポイント
@public_router.post("/fetch-rss")
async def fetch_rss(
    background_tasks: BackgroundTasks,
    config: Annotated[RSSConfig, Body(...)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> FetchResponse:
    """
    指定されたRSS設定で記事を非同期的に取得します。

    取得した記事はデータベースに保存されます。
    """

    def save_rss_articles(
        articles: list[RSSArticle],
        config: RSSConfig,
        session: AsyncSession,
    ) -> None:
        """RSS記事をデータベースに保存する"""
        article_service = ArticleService(session)
        source_url = config.rss_urls[0].url if config.rss_urls else ""

        saved_articles = article_service.save_rss_articles(
            rss_articles=articles,
            source_name=config.name,
            source_url=source_url,
        )
        logger.info("RSSフィードから%s件の記事を保存しました", len(saved_articles))

    try:
        # RSSフィードから記事を取得
        fetcher = RSSFetcher(days_threshold=config.days_threshold)
        rss_result = await fetcher.fetch_rss_feeds(config)
        logger.info("RSSフィード取得完了。取得記事数: %d", len(rss_result.articles))
        # バックグラウンドタスクとして記事を保存
        background_tasks.add_task(
            save_rss_articles,
            rss_result.articles,
            config=config,
            session=session,
        )
        logger.info("バックグラウンドタスクとして記事保存を追加しました")
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"RSS取得または保存中にエラーが発生しました: {e!s}",
        ) from e
    else:
        return FetchResponse(
            message="バックグラウンドタスクとして記事保存を追加しました",
        )
