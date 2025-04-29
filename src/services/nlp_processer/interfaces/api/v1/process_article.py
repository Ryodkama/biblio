import logging

from fastapi import APIRouter, Request
from pydantic import BaseModel

# 公開APIルーター
public_router = APIRouter()

logger = logging.getLogger(__name__)


class ProcesserArticleRequest(BaseModel):
    title: str
    text: str


class ProcesserArticleResponse(BaseModel):
    summary: str
    tags: list[str]


# 各エンドポイントでセッションを使用する例
@public_router.post("/process_article")
async def process_article(
    processer_article_request: ProcesserArticleRequest,
    request: Request,
) -> ProcesserArticleResponse:
    """特定の記事を取得する"""
    logger.info(request.app.state.config)
    logger.info(processer_article_request)
    return ProcesserArticleResponse(
        summary="hoge",
        tags=["hoge", "fuga", "piyo"],
    )
