from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from services.article_collector.infrastructure.models.models import Base


class Article(Base):
    __tablename__ = "articles"

    id = Column(String(36), primary_key=True)
    title = Column(String(255))
    content = Column(Text)
    url = Column(String(255))
    published_at = Column(DateTime)
    summary = Column(Text)
    tags = relationship("Tag", secondary="article_tags")

    def add_summary(self, summary: str) -> None:
        self.summary = summary

class Tag(Base):
    __tablename__ = "tags"

    id = Column(String(36), primary_key=True)
    name = Column(String(255))

class ArticleTag(Base):
    __tablename__ = "article_tags"

    article_id = Column(String(36), ForeignKey("articles.id"), primary_key=True)
    tag_id = Column(String(36), ForeignKey("tags.id"), primary_key=True)
