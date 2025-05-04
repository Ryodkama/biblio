import asyncio
import logging
from asyncio import Task

from modules.framework.src.service_registry.registry import register_service
from modules.framework.src.service_registry.service import BibService

# サービスのconfigクラスとsettingsモデルをインポート
from src.services.exercise.config import ExerciseServiceConfig, ExerciseServiceSettings

# データベース初期化関数をインポート
from src.services.exercise.infrastructure.database.db import startup_db_client

logger = logging.getLogger(__name__)


@register_service
class ExerciseService(BibService[ExerciseServiceSettings]):
    """エクササイズサービス実装"""

    # データベース初期化タスクを保持するためのクラス変数
    _db_init_task: Task | None = None

    @classmethod
    def initialize_service(cls, settings: dict | None = None) -> None:
        """サービス初期化ロジック"""
        logger.debug("Initializing ExerciseService with settings: %s", settings)

        # configクラスを登録
        cls.register_config_class(ExerciseServiceConfig)

        # 公開ルーターを登録 (モジュールパスを指定)
        cls.register_public_routers([
            "src.services.exercise.interfaces.api.v1.endpoints:public_router",
        ])

        # 内部ルーターを登録 (モジュールパスを指定)
        cls.register_internal_routers([
            "src.services.exercise.interfaces.api.v1.internal.internal_endpoints:router",
        ])

        # 登録されたサービスconfigを取得
        service_config = cls.get_service_config()
        logger.debug("Service config: %s", service_config)

        # データベースconfig情報をログ出力 (例)
        logger.debug(
            "Database config: %s:%s/%s",
            service_config.database.host,
            service_config.database.port,
            service_config.database.database,
        )

        # データベース初期化処理を非同期タスクとして実行 (必要に応じて)
        cls._db_init_task = asyncio.create_task(
            startup_db_client(service_config.database),
        )

        logger.info("ExerciseService initialized successfully")

    # 必要に応じて、シャットダウンメソッドを追加
    # @classmethod
    # async def shutdown_service(cls) -> None:
    #     """サービスシャットダウンロジック"""
    #     logger.info("Shutting down ExerciseService")
    #     # データベース接続のクローズやその他のクリーンアップ処理
    #     if cls._db_init_task and not cls._db_init_task.done():
    #         cls._db_init_task.cancel()
    #     logger.info("ExerciseService shut down successfully")
