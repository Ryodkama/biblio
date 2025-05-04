import asyncio
import logging
from asyncio import Task

from modules.framework.src.service_registry.registry import register_service
from modules.framework.src.service_registry.service import BibService

# サービス固有の設定クラスをインポート
from src.services.article_collector.config import ArticleCollectorConfig, ArticleServiceConfig
from src.services.article_collector.infrastructure.database.db import startup_db_client

logger = logging.getLogger(__name__)


@register_service
class ArticleCollectorService(BibService[ArticleServiceConfig]):
    """記事収集サービス"""

    @classmethod
    def initialize_service(cls, settings: dict | None = None) -> None:
        """サービスの初期化処理"""
        logger.debug("Initializing ArticleCollectorService with settings: %s", settings)

        # 設定クラスを登録
        cls.register_config_class(ArticleCollectorConfig)

        # 公開ルーターを登録
        cls.register_public_routers(
            [
                "src.services.article_collector.interfaces.api.v1.articles:public_router",
            ],
        )

        # 内部ルーターを登録
        cls.register_internal_routers(
            [
                "src.services.article_collector.interfaces.api.v1.internal.sync:router",
                "src.services.article_collector.interfaces.api.v1.internal.article:router",
            ],
        )

        # 設定情報をログに出力
        service_config = cls.get_service_config()
        logger.debug("Service config: %s", service_config)
        if service_config:
            logger.info("Service config loaded with %d sources", len(service_config.sources))
        logger.debug("Database config: %s:%s/%s", service_config.database.host, service_config.database.port, service_config.database.database)

        # データベース初期化
        cls._db_init_task: Task =  asyncio.create_task(startup_db_client(service_config.database))

        logger.info("ArticleCollectorService initialized successfully")
