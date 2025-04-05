from fastapi import APIRouter

from src.services.article_collector.config import ArticleServiceConfig
from src.services.article_collector.server import ArticleCollectorService

# 内部APIルーター
router = APIRouter()


# 依存関係関数
def get_article_config() -> ArticleServiceConfig:
    """記事サービスの設定を取得する"""
    return ArticleCollectorService.get_service_config()


@router.post("/")
async def sync_articles() -> dict:
    """記事を同期する内部API"""
    # 実装...
    return {"status": "success"}


@router.get("/status")
async def sync_status() -> dict:
    """同期状態を取得する内部API"""
    # 実装...
    return {"last_sync": "2025-03-20T00:00:00"}
