from pydantic import BaseModel, Field, HttpUrl

from modules.framework.mysql.database import DatabaseConfig
from modules.framework.src.config.base import ConfigBase


class ArticleSourceConfig(BaseModel):
    """記事ソースの設定"""

    name: str
    url: HttpUrl
    api_key: str | None = None
    enabled: bool = True
    fetch_interval: int = 3600  # デフォルトは1時間ごと
    timeout: int = 30  # 秒
    retry_count: int = 3


class ArticleServiceConfig(BaseModel):
    """記事収集サービスの設定"""

    # 記事取得先URLリスト
    sources: list[ArticleSourceConfig] = Field(default_factory=list)

    # 記事キャッシュ設定
    cache_enabled: bool = True
    cache_ttl: int = 1800  # 秒

    # ページネーション設定
    default_page_size: int = 20
    max_page_size: int = 100

    # 記事処理設定
    auto_categorize: bool = True
    extract_keywords: bool = True
    summarize: bool = False

    # 外部API連携設定
    notify_on_new: bool = False
    notification_endpoint: HttpUrl | None = None

    api_key: str | None = None

    # データベース設定を追加
    database: DatabaseConfig = Field(
        default_factory=lambda: DatabaseConfig(
            host="localhost",
            port=3306,
            user="",
            password="",
            database="",
            pool_size=5,
            ),
    )


class ArticleCollectorConfig(ConfigBase[ArticleServiceConfig]):
    """記事収集サービスの設定管理クラス"""

    @classmethod
    def get_default(cls) -> ArticleServiceConfig:
        """デフォルト設定を取得する"""
        # デフォルトの記事ソース
        # ここはデータベースに情報を保存するように変更する可能性があります
        default_sources = [
            ArticleSourceConfig(
                name="Tech News",
                url="https://example.com/tech-news",
                enabled=True,
                fetch_interval=1800,  # 30分ごと
            ),
            ArticleSourceConfig(
                name="Science Blog",
                url="https://example.com/science-blog",
                enabled=True,
                fetch_interval=3600,  # 1時間ごと
            ),
            ArticleSourceConfig(
                name="Business Updates",
                url="https://dexample.com/business",
                enabled=False,  # デフォルトでは無効
                fetch_interval=7200,  # 2時間ごと
            ),
        ]

        # デフォルト設定を返す
        return ArticleServiceConfig(
            sources=default_sources,
            cache_enabled=True,
            cache_ttl=1800,
            default_page_size=20,
            max_page_size=100,
            auto_categorize=True,
            extract_keywords=True,
            summarize=False,
            notify_on_new=False,
            api_key=None,
            database=DatabaseConfig(
                host="localhost",
                port=3306,
                user="",
                password="",
                database="",
                pool_size=5,
                max_overflow=10,
                pool_timeout=30,
                pool_recycle=1800,
            ),
        )

    @classmethod
    def validate(cls, config: ArticleServiceConfig) -> tuple[bool, list[str]]:
        """設定値を検証する"""
        errors = []

        # ソース設定の検証
        for _, source in enumerate(config.sources):
            if source.enabled:
                if source.fetch_interval <= 0:
                    errors.append(f"Source {source.name}: fetch_interval must be greater than 0")

                if source.timeout <= 0:
                    errors.append(f"Source {source.name}: timeout must be greater than 0")

                if source.retry_count < 0:
                    errors.append(f"Source {source.name}: retry_count must be non-negative")

        # 通知設定の検証
        if config.notify_on_new and not config.notification_endpoint:
            errors.append("notification_endpoint must be set when notify_on_new is enabled")

        return len(errors) == 0, errors

    @classmethod
    def get_model_class(cls) -> type[ArticleServiceConfig]:
        """設定モデルクラスを取得する"""
        return ArticleServiceConfig
