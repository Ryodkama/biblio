from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.article_collector.config import ArticleServiceConfig
from src.services.article_collector.infrastructure.database.db import get_session
from src.services.article_collector.infrastructure.repositories.article_repository import ArticleRepository
from src.services.article_collector.server import ArticleCollectorService

# 公開APIルーター
public_router = APIRouter()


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
    return {"id": article_id, "title": request.app.state.config, "article": article}
