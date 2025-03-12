import logging
import os

import uvicorn
from fastapi import FastAPI

from modules.framework.microservice.service_register import ServiceRegister
from src.services.article_collector.infrastructure.database. config import DatabaseConfig as DatabaseConnectionConfig
from src.services.article_collector.infrastructure.database.config import load_config
from src.services.article_collector.infrastructure.database.db import database


def setup_database() -> None:
    """データベース設定をセットアップする"""
    config = load_config()

    # データベース設定の更新
    db_config = DatabaseConnectionConfig(
        host=config.db.host,
        port=config.db.port,
        user=config.db.user,
        password=config.db.password,
        database=config.db.database,
        pool_size=config.db.pool_size,
        max_overflow=config.db.max_overflow,
        pool_timeout=config.db.pool_timeout,
        pool_recycle=config.db.pool_recycle,
    )
    database.set_config(db_config)  # データベース設定を更新

def create_app() -> FastAPI:
    """記事収集サービスのアプリケーションを作成する

    Returns
    -------
    FastAPI
        設定されたFastAPIアプリケーション

    """
    config = load_config()

    # マイクロサービスフレームワークを初期化
    service = ServiceRegister(
        service_name="article_collector",
        api_module_path="src.services.article_collector.interfaces.api.api",
        version="1.0.0",
        debug=config.debug,
    )

    # データベースをセットアップ
    service.setup_database(setup_database)

    # アプリケーションを作成
    return service.create_app()

# アプリケーションのインスタンスを作成
app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("SERVICE_PORT", "8000"))
    import logging
    logging.basicConfig(level=logging.INFO)
    logging.info("Starting article_collector service on port %s...", port)
    uvicorn.run("src.services.article_collector.main:app", host="127.0.0.1", port=port, reload=True)
