# from src.services.article_collector.infrastructure.repositories.article_repository import (
#     ArticleRepository,
#     ArticleSourceRepository,
#     TagRepository,
# )
from collections.abc import Callable
from contextlib import AsyncContextManager

from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.unit_of_work import SqlAlchemyUnitOfWork


class ArticleCollectorUnitOfWork(SqlAlchemyUnitOfWork):
    """Article Collector用のUnit of Work実装"""

    def __init__(self, session_factory: Callable[[], AsyncContextManager[AsyncSession]]) -> None:
        """データベースセッションファクトリを受け取る"""
        super().__init__(session_factory)

        # 必要に応じてリポジトリを初期化
        # self.articles = None

    async def __aenter__(self) -> "ArticleCollectorUnitOfWork":
        await super().__aenter__()
        # セッションが利用可能になったらリポジトリを初期化
        # self.articles = ArticleRepository(self.session)
        return self

    # async def __aenter__(self) -> "ArticleCollectorUnitOfWork":
    #     await super().__aenter__()
    #     self.articles = ArticleRepository(self.session)
    #     self.article_sources = ArticleSourceRepository(self.session)
    #     self.tags = TagRepository(self.session)
    #     return self
