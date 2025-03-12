from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.database import Database, DatabaseConfig
from src.services.article_collector.infrastructure.repositories.unit_of_work import ArticleCollectorUnitOfWork

# TODO: 環境変数から取得する
database_config = DatabaseConfig(
    host="localhost",
    port=3306,
    user="root",
    password="rootpassword",
    database="mydb",
)

# シングルインスタンス
database = Database(database_config)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI の依存性注入で使用するセッションプロバイダー"""
    async with database.session() as session:
        yield session


async def get_unit_of_work() -> AsyncGenerator[ArticleCollectorUnitOfWork, None]:
    """FastAPI の依存性注入で使用する UnitOfWork プロバイダー"""
    uow = ArticleCollectorUnitOfWork(database.session)
    async with uow:
        yield uow


# FastAPI アプリケーション起動時に呼び出すイベントハンドラー
async def startup_db_client() -> None:
    # アプリケーション起動時にデータベースにテーブルを作成
    await database.create_database()


# FastAPI アプリケーション終了時に呼び出すイベントハンドラー
async def shutdown_db_client() -> None:
    # アプリケーション終了時にデータベース接続を閉じる
    await database.close()
