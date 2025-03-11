from datetime import datetime

from sqlalchemy.future import select

from modules.framework.mysql.mysql_connector import MySQLConnector
from services.article_collector.infrastructure.models.article import Article


class ArticleRepository:
    """記事のデータ操作を行うリポジトリ."""

    def __init__(self, connector: MySQLConnector) -> None:
        self.connector = connector
    async def create_article(self, title: str, content: str, url: str, published_at: datetime, summary: str | None = None) -> Article:
        """記事の作成."""
        async with self.connector.get_session() as session:
            db_article = Article(title=title, content=content, url=url, published_at=published_at, summary=summary)
            session.add(db_article)
            await session.commit()
            return db_article

    async def get_article_by_id(self, article_id: int) -> Article | None:
        """記事の取得."""
        async with self.connector.get_session() as session:
            result = await session.execute(select(Article).filter(Article.id == article_id))
            return result.scalars().first()
