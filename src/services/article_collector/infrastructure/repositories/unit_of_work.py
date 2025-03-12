from collections.abc import Callable
from contextlib import AbstractAsyncContextManager as AsyncContextManager

from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.unit_of_work import SqlAlchemyUnitOfWork
from src.services.article_collector.infrastructure.repositories.article_repository import (
    ArticleRepository,
    ArticleSourceRepository,
    TagRepository,
)


class ArticleCollectorUnitOfWork(SqlAlchemyUnitOfWork):
    """記事収集サービス用の Unit of Work"""

    def __init__(self, session_factory: Callable[[], AsyncContextManager[AsyncSession]]) -> None:
        super().__init__(session_factory)
        self.articles = None
        self.article_sources = None
        self.tags = None

    async def __aenter__(self) -> "ArticleCollectorUnitOfWork":
        await super().__aenter__()
        self.articles = ArticleRepository(self.session)
        self.article_sources = ArticleSourceRepository(self.session)
        self.tags = TagRepository(self.session)
        return self
