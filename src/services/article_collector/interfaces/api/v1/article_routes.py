from datetime import datetime

from fastapi import APIRouter, HTTPException

from src.services.article_collector.infrastructure.repositories.article_repository import ArticleRepository

router = APIRouter()

@router.get("/articles/{article_id}")
async def get_article(article_id: str) -> dict:
    article = await ArticleRepository.get_article_by_id(article_id)
    if article:
        return {"article": article}
    raise HTTPException(status_code=404, detail="Article not found")

@router.post("/articles/")
async def create_article(title: str, content: str, url: str, published_at: datetime) -> dict:
    article = await ArticleRepository.create_article(title, content, url, published_at)
    return {"message": "Article added successfully", "article": article}
