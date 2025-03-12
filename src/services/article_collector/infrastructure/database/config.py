import os

from pydantic import BaseModel


class DatabaseConfig(BaseModel):
    """データベース設定"""

    host: str
    port: int
    user: str
    password: str
    database: str
    pool_size: int = 5
    max_overflow: int = 10
    pool_timeout: int = 30
    pool_recycle: int = 1800


class AppConfig(BaseModel):
    """アプリケーション設定"""

    db: DatabaseConfig
    app_name: str = "article_collector"
    debug: bool = False


def load_config() -> AppConfig:
    """環境変数から設定を読み込む"""
    return AppConfig(
        db=DatabaseConfig(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", "password"),
            database=os.getenv("DB_NAME", "article_collector"),
            pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
            max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
            pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", "30")),
            pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "1800")),
        ),
        app_name=os.getenv("APP_NAME", "article_collector"),
        debug=os.getenv("DEBUG", "False").lower() == "true",
    )
