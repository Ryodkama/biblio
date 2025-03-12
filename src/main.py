import importlib
import logging
import os
from pathlib import Path
from typing import Any

import uvicorn
import yaml
from fastapi import FastAPI


def load_services_config(config_path: str = "deployments/services.yaml") -> dict[str, Any]:
    """サービス設定ファイルを読み込む

    Parameters
    ----------
    config_path: str
        設定ファイルのパス

    Returns
    -------
    Dict[str, Any]
        サービス設定の辞書

    """
    try:
        with Path(config_path).open() as file:
            return yaml.safe_load(file)
    except FileNotFoundError:
        logging.exception("Warning: Services config file not found at %s", config_path)
        return {"services": {}}

def get_enabled_services(config: dict[str, Any]) -> list[str]:
    """有効化されているサービスのリストを取得

    Parameters
    ----------
    config: Dict[str, Any]
        サービス設定の辞書

    Returns
    -------
    List[str]
        有効化されているサービス名のリスト

    """
    if not config or "services" not in config:
        return []

    return [
        service_name for service_name, service_config in config["services"].items()
        if service_config.get("enabled", False)
    ]

def import_service_app(service_name: str) -> FastAPI | None:
    """サービスのAPIアプリケーションを動的にインポートする

    Parameters
    ----------
    service_name: str
        サービス名

    Returns
    -------
    Optional[FastAPI]
        サービスのAPIアプリケーション、インポートできない場合はNone

    """
    try:
        # サービスのAPIインターフェースモジュールを動的にインポート
        module_path = f"src.services.{service_name}.interfaces.api.register"
        api_module = importlib.import_module(module_path)

        # app属性が存在するか確認
        if hasattr(api_module, "app"):
            return api_module.app
        logging.warning("Warning: No 'app' found in %s", module_path)
    except ImportError:
        logging.exception("Could not import API for service %s", service_name)
        return None
    return None

def create_main_app() -> FastAPI:
    """全サービスを統合したメインアプリケーションを作成する

    Returns
    -------
    FastAPI
        設定されたFastAPIアプリケーション

    """
    # サービス設定を読み込む
    services_config = load_services_config()

    # 有効なサービスのリストを取得
    enabled_services = get_enabled_services(services_config)

    # メインアプリケーション
    main_app = FastAPI(
        title="Microservices API",
        description="統合マイクロサービスAPI",
        version="1.0.0",
    )

    # 各サービスをマウント
    mounted_services = []
    for service_name in enabled_services:
        service_config = services_config["services"].get(service_name, {})
        endpoints = service_config.get("endpoints", [])

        # サービスのAPIをインポート
        service_api = import_service_app(service_name)

        if service_api:
            # 設定されたエンドポイントでマウント
            for endpoint in endpoints:
                if endpoint.get("enabled", True):
                    endpoint_path = endpoint.get("path", f"/api/{service_name}")
                    main_app.mount(endpoint_path, service_api)
                    import logging
                    logging.info("Mounted %s API at %s", service_name, endpoint_path)
                    mounted_services.append(f"{service_name} at {endpoint_path}")

    # ルートエンドポイント
    @main_app.get("/")
    async def root() -> dict[str, Any]:
        return {
            "message": "Welcome to Biblio API",
            "version": "1.0.0",
            "active_services": mounted_services,
        }

    # ヘルスチェックエンドポイント
    @main_app.get("/health")
    async def health_check() -> dict[str, Any]:
        return {
            "status": "healthy",
            "active_services": mounted_services,
        }

    return main_app

# アプリケーションのインスタンスを作成
app = create_main_app()

if __name__ == "__main__":
    port = int(os.getenv("SERVICE_PORT", "8000"))
    import logging
    logging.basicConfig(level=logging.INFO)
    logging.info("Starting integrated microservices on port %d...", port)
    uvicorn.run("src.main:app", host="127.0.0.1", port=port, reload=True)
