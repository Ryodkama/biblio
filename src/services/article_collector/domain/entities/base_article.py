import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class ArticleId(str):
    __slots__ = ()

    @classmethod
    def generate(cls) -> "ArticleId":
        return cls(str(uuid.uuid4()))


class SourceId(str):
    __slots__ = ()

    @classmethod
    def generate(cls) -> "SourceId":
        return cls(str(uuid.uuid4()))


class TagId(str):
    __slots__ = ()

    @classmethod
    def generate(cls) -> "TagId":
        return cls(str(uuid.uuid4()))


class Tag(BaseModel):
    model_config = {
        "arbitrary_types_allowed": True,
    }

    id: TagId
    name: str

    @classmethod
    def create(cls, name: str) -> "Tag":
        return cls(id=TagId.generate(), name=name)


class ArticleSource(BaseModel):
    model_config = {
        "arbitrary_types_allowed": True,
    }

    id: SourceId
    name: str
    url: HttpUrl
    type: str  # "rss" or "api"
    config: dict[str, Any] = {}
    created_at: datetime = Field(default_factory=datetime.now)

    @classmethod
    def create(cls, name: str, url: HttpUrl, source_type: str, config: dict[str, Any] | None = None) -> "ArticleSource":
        return cls(
            id=SourceId.generate(),
            name=name,
            url=url,
            type=source_type,
            config=config or {},
        )


class Article(BaseModel):
    model_config = {
        "arbitrary_types_allowed": True,
    }

    id: ArticleId
    title: str
    content: str
    url: HttpUrl
    published_at: datetime
    source_id: SourceId
    summary: str | None = None
    tags: list[TagId] = []
    vector_embedding: list[float] | None = None
    created_at: datetime = Field(default_factory=datetime.now)

    @classmethod
    def create(cls, title: str, content: str, url: HttpUrl, published_at: datetime, source_id: SourceId) -> "Article":
        return cls(
            id=ArticleId.generate(),
            title=title,
            content=content,
            url=url,
            published_at=published_at,
            source_id=source_id,
        )

    def add_summary(self, summary: str) -> "Article":
        return self.model_copy(update={"summary": summary})

    def add_tags(self, tag_ids: list[TagId]) -> "Article":
        return self.model_copy(update={"tags": tag_ids})
