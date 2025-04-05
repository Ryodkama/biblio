import logging
from collections.abc import AsyncGenerator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.database import Database, DatabaseConfig

logger = logging.getLogger(__name__)


# DatabaseFactory クラスを作成
class DatabaseFactory:
    """データベース接続を管理するファクトリクラス"""

    _instance: Database | None = None

    @classmethod
    def get_database(cls, settings: DatabaseConfig | None = None) -> Database:
        """データベースインスタンスを取得する"""
        # インスタンスが存在する場合は、そのインスタンスを返す
        if cls._instance is not None:
            return cls._instance

        # デフォルト設定
        default_config = {
            "host": "localhost",
            "port": 3306,
            "user": "root",
            "password": "rootpassword",
            "database": "test",
        }
        print("````````````````````````````````")
        # 設定が渡された場合は、その値を使用
        config = default_config.copy()
        print("before",settings)
        if settings is not None:
            config = settings
            print("after",settings)

        # DatabaseConfigオブジェクトを作成
        db_config = config

        # インスタンスを作成
        cls._instance = Database(db_config)

        return cls._instance
    @classmethod
    def reset(cls) -> None:
        """データベースインスタンスをリセット"""
        if cls._instance is not None:
            # データベース接続を閉じる処理があれば追加
            cls._instance = None

    # 既存のメソッドは省略...

# グローバル変数の変更
database = None  # 初期値はNone
# グローバルインスタンス - 後方互換性のため
# database = DatabaseFactory.get_database()

# UnitOfWork を取得する関数は移動またはローカルインポートに変更
async def get_unit_of_work() -> AsyncGenerator[AsyncSession, None]:
    """UnitOfWorkプロバイダー - ローカルインポートを使用"""
    # ローカルインポートで循環参照を回避
    from src.services.article_collector.infrastructure.repositories.unit_of_work import ArticleCollectorUnitOfWork

    db = DatabaseFactory.get_database()
    uow = ArticleCollectorUnitOfWork(db.session)
    async with uow:
        yield uow

# FastAPI アプリケーション起動時に呼び出すイベントハンドラー
async def startup_db_client(settings: dict | None = None) -> None:
    """データベース接続の初期化"""
    try:

        # データベースインスタンスを取得 (設定を渡す)
        db = DatabaseFactory.get_database(settings)

        logger.info("Database connection initialized: %s:%s/%s", db.config.host, db.config.port, db.config.database)

    except Exception :
        logger.exception("Database connection initialization failed")
        raise

# get_session 関数を修正
async def get_session(request: Request) -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 用セッションプロバイダー"""
    # アプリケーションの状態から設定を取得
    settings = request.app.state.config.settings.get("database", {})
    print("db 設定",settings)

    db = DatabaseFactory.get_database(settings)
    async with db.session() as session:
        yield session

# FastAPI アプリケーション終了時に呼び出すイベントハンドラー
async def shutdown_db_client() -> None:
    """アプリケーション終了時にデータベース接続を閉じる"""
    try:
        # データベース接続を閉じる処理
        if DatabaseFactory._instance is not None:
            await DatabaseFactory._instance.close()

        # インスタンスをリセット
        DatabaseFactory.reset()
    except Exception:
        logger.exception("Database shutdown failed")
