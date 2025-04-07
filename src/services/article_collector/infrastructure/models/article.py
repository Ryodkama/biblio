from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Table, Text
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.services.article_collector.infrastructure.models.models import Base

# Many-to-many relationship table for Article and Tag
article_tag = Table(
    "article_tag",
    Base.metadata,
    Column("article_id", String(36), ForeignKey("articles.id"), primary_key=True),
    Column("tag_id", String(36), ForeignKey("tags.id"), primary_key=True),
)


class ArticleSourceModel(AsyncAttrs, Base):
    __tablename__ = "article_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(767), nullable=False, unique=True)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    config: Mapped[dict] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    articles: Mapped[list["ArticleModel"]] = relationship("ArticleModel", back_populates="source")


class TagModel(AsyncAttrs, Base):
    __tablename__ = "tags"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)

    articles: Mapped[list["ArticleModel"]] = relationship(
        "ArticleModel",
        secondary=article_tag,
        back_populates="tags",
    )


class ArticleModel(AsyncAttrs, Base):
    __tablename__ = "articles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str] = mapped_column(String(767), nullable=False, unique=True)
    published_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("article_sources.id"), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    vector_embedding: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    source: Mapped[ArticleSourceModel] = relationship("ArticleSourceModel", back_populates="articles")
    tags: Mapped[list[TagModel]] = relationship(
        "TagModel",
        secondary=article_tag,
        back_populates="articles",
    )
