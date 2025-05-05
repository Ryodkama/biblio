import logging
from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.database import Database, DatabaseConfig

# サービスのconfigをインポートしてデータベース設定にアクセス
if TYPE_CHECKING:
    from src.services.exercise.config import ExerciseServiceSettings

logger = logging.getLogger(__name__)


class DatabaseFactory:
    """データベース接続ファクトリクラス"""

    _instance: Database | None = None

    @classmethod
    def get_database(cls, settings: DatabaseConfig | None = None) -> Database:
        """データベースインスタンスを取得する"""
        if cls._instance is not None:
            return cls._instance

        if settings is None:
            # 設定が提供されない場合のデフォルト設定へのフォールバック
            # 実際には、設定はサービスconfigから取得されるべき
            settings = DatabaseConfig()
            logger.warning(
                "Database settings not provided to DatabaseFactory. Using default.",
            )

        # インスタンスを作成
        cls._instance = Database(settings)
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """データベースインスタンスをリセットする"""
        if cls._instance is not None:
            cls._instance = None


# アプリケーション起動時に呼び出されるイベントハンドラ
async def startup_db_client(settings: DatabaseConfig | None = None) -> None:
    """データベース接続を初期化する"""
    try:
        # データベースインスタンスを取得
        db = DatabaseFactory.get_database(settings)
        logger.debug(
            "Database connection initialized: %s:%s/%s",
            db.config.host,
            db.config.port,
            db.config.database,
        )
    except Exception:
        logger.exception("Database connection initialization failed")
        raise


# FastAPI用セッションプロバイダー
async def get_session(request: Request) -> AsyncGenerator[AsyncSession, None]:
    """FastAPI用セッションプロバイダー"""
    # アプリケーションの状態からサービスconfigを取得
    service_config: ExerciseServiceSettings = request.app.state.config["exercise"].database
    db_settings = service_config.database  # サービスconfigからデータベース設定を取得
    db = DatabaseFactory.get_database(db_settings)
    async with db.session() as session:
        yield session
