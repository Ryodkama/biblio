from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.services.article_collector.infrastructure.database.db import get_session
from src.services.article_collector.infrastructure.repositories.article_repository import ArticleRepository

router = APIRouter()


def get_article_repository(session: Session = Depends(get_session)) -> ArticleRepository:
    return ArticleRepository(session)

@router.get("/articles/{article_id}", response_model=dict)
async def get_article(
    article_id: str,
    repo: ArticleRepository = Depends(get_article_repository),
) -> dict:
    article = await repo.find_by_id(article_id)
    if article:
        return {"article": article}
    raise HTTPException(status_code=404, detail="Article not found")

@router.post("/articles/", response_model=dict)
async def create_article(
    title: str,
    content: str,
    url: str,
    published_at: datetime,
    repo: ArticleRepository = Depends(get_article_repository),
) -> dict:
    article = await repo.save(title, content, url, published_at)
    return {"message": "Article added successfully", "article": article}
