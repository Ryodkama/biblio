import logging

from modules.framework.src.service_registry.registry import register_service
from modules.framework.src.service_registry.service import BibService

# サービス固有の設定クラスをインポート
from src.services.nlp_processer.config import NlpProcesserConfig

logger = logging.getLogger(__name__)


@register_service
class NlpProcesserService(BibService[NlpProcesserConfig]):
    """記事収集サービス"""

    @classmethod
    def initialize_service(cls, settings: dict | None = None) -> None:
        """サービスの初期化処理"""
        logger.info("Initializing NlpProcesserService with settings: %s", settings)

        # 設定クラスを登録
        cls.register_config_class(NlpProcesserConfig)

        # 公開ルーターを登録
        cls.register_public_routers(
            [
                "src.services.nlp_processer.interfaces.api.v1.process_article:public_router",
            ],
        )

        # 内部ルーターを登録
        cls.register_internal_routers(
            [
                "src.services.nlp_processer.interfaces.api.v1.internal.sync:router",
            ],
        )

        # 設定情報をログに出力
        service_config = cls.get_service_config()
        logger.debug("Service config: %s", service_config)
        if service_config:
            logger.info("Service config loaded successfully")

        logger.info("NlpProcesserService initialized successfully")
