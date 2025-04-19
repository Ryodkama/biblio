from abc import ABC, abstractmethod

from src.services.article_collector.domain.entities.base_article import Article, ArticleId, ArticleSource, SourceId, Tag, TagId


class ArticleRepository(ABC):
    @abstractmethod
    async def save(self, article: Article) -> Article:
        pass

    @abstractmethod
    async def get_by_id(self, article_id: ArticleId) -> Article | None:
        pass

    @abstractmethod
    async def list(self, limit: int = 100, offset: int = 0) -> list[Article]:
        pass

    # @abstractmethod
    # async def find_by_url(self, url: HttpUrl) -> Article | None:
    #     pass


class SourceRepository(ABC):
    @abstractmethod
    async def save(self, source: ArticleSource) -> ArticleSource:
        pass

    @abstractmethod
    async def get_by_id(self, source_id: SourceId) -> ArticleSource | None:
        pass

    @abstractmethod
    async def list(self) -> list[ArticleSource]:
        pass


class TagRepository(ABC):
    @abstractmethod
    async def save(self, tag: Tag) -> Tag:
        pass

    @abstractmethod
    async def get_by_id(self, tag_id: TagId) -> Tag | None:
        pass

    @abstractmethod
    async def find_by_name(self, name: str) -> Tag | None:
        pass

    @abstractmethod
    async def list(self) -> list[Tag]:
        pass
