import importlib
import logging
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI


class ServiceRegister:
    """マイクロサービスを構築するための共通フレームワーク"""

    def __init__(
        self,
        service_name: str,
        api_module_path: str,
        version: str = "1.0.0",
        *,
        debug: bool = False,
    ) -> None:
        """初期化メソッド

        Parameters
        ----------
        service_name: str
            サービス名
        api_module_path: str
            APIモジュールのパス (例: "src.services.article_collector.interfaces.api")
        version: str
            APIバージョン
        debug: bool
            デバッグモード

        """
        self.service_name = service_name
        self.api_module_path = api_module_path
        self.version = version
        self.debug = debug
        self.app = None
        self.api_router = None

    def setup_database(self, db_setup_func: Callable) -> None:
        """データベース設定をセットアップする

        Parameters
        ----------
        db_setup_func: Callable
            データベースセットアップ関数

        """
        db_setup_func()

    def _auto_discover_api_routes(self) -> list[Path]:
        """interfaces/api ディレクトリ内のAPIルートファイルを自動発見する

        Returns
        -------
        List[Path]
            発見されたAPIルートファイルのリスト

        """
        # サービスのルートディレクトリパスを構築
        service_dir = Path(f"src/services/{self.service_name}")

        # APIインターフェースディレクトリ
        api_dir = service_dir / "interfaces" / "api"

        # 存在しない場合は空リストを返す
        if not api_dir.exists():
            logging.exception("API directory not found: {api_dir}")
            return []

        # Pythonファイルを検索 (recursive=True でサブディレクトリも含む)
        api_files = list(api_dir.glob("**/*.py"))

        # __init__.pyと__pycache__を除外
        return [f for f in api_files if f.name != "__init__.py" and "__pycache__" not in str(f)]

    def _import_router_from_file(self, file_path: Path) -> APIRouter | None:
        """ファイルからルーターをインポートする

        Parameters
        ----------
        file_path: Path
            ルーターファイルのパス

        Returns
        -------
        Optional[APIRouter]
            インポートされたAPIRouter、見つからない場合はNone

        """
        try:
            # ファイルパスをモジュールパスに変換
            # Example of a module path: src/services/article_collector/interfaces/api/v1/article_routes.py
            # -> src.services.article_collector.interfaces.api.v1.article_routes
            rel_path = file_path.relative_to(Path.cwd())
            module_path = str(rel_path).replace("/", ".").replace("\\", ".").replace(".py", "")

            # モジュールをインポート
            module = importlib.import_module(module_path)

            # Look for the router in the module (following standard naming conventions)
            if hasattr(module, "router"):
                return module.router
            if hasattr(module, "app"):
                return module.app
            logging.exception("No router or app found in {module_path}")
        except (ImportError, AttributeError):
            logging.exception("Error importing router from {file_path}")
            return None
        return None

    def _get_prefix_from_file_path(self, file_path: Path) -> str:
        """ファイルパスからAPIプレフィックスを決定する

        Parameters
        ----------
        file_path: Path
            ルーターファイルのパス

        Returns
        -------
        str
            APIプレフィックス

        """
        # api ディレクトリからの相対パスを取得
        api_index = str(file_path).find("interfaces/api")
        if api_index == -1:
            return ""

        rel_path = str(file_path)[api_index + len("interfaces/api"):].replace(".py", "")

        # ファイル名がルートを表す場合は除外 (例: article_routes.py -> 除外)
        parts = [p for p in rel_path.split("/") if not p.endswith("_routes")]

        # 空のパーツを除外
        parts = [p for p in parts if p]

        # プレフィックスを構築
        if parts:
            return "/" + "/".join(parts)
        return ""

    def load_api_routes(self) -> None:
        """サービスのAPIルートを自動的に読み込む"""
        # APIルートファイルを自動発見
        api_files = self._auto_discover_api_routes()
        logging.info("Discovered {len(api_files)} API route files")

        # api.pyファイルを特別に探す
        api_file = Path("src/services/{self.service_name}/interfaces/api.py")
        if api_file.exists():
            main_router = self._import_router_from_file(api_file)
            if main_router:
                self.main_router = main_router
                logging.info("Loaded main router from {api_file}")
                return

        # 各ファイルからルーターをインポートしてマウント
        for file_path in api_files:
            router = self._import_router_from_file(file_path)
            if router:
                # ファイルパスからプレフィックスを決定
                prefix = self._get_prefix_from_file_path(file_path)
                # メインルーターにマウント
                self.main_router.include_router(router, prefix=prefix)
                logging.info("Mounted router from {file_path} with prefix {prefix}")

    def create_app(self) -> FastAPI:
        """FastAPIアプリケーションを作成する

        Returns
        -------
        FastAPI
            設定されたFastAPIアプリケーション

        """
        # APIモジュールを動的にインポート
        try:
            api_module = importlib.import_module(self.api_module_path)
            self.api_router = api_module.app

            if not isinstance(self.api_router, APIRouter):
                error_message = f"Module {self.api_module_path} does not export a FastAPI APIRouter as 'app'"
                raise TypeError(error_message)

        except (ImportError, AttributeError):
            logging.exception("Error loading API module %s", self.api_module_path)
            # APIルーターがない場合は空のルーターを作成
            self.api_router = APIRouter()

        # メインアプリケーション
        self.app = FastAPI(
            title=f"{self.service_name.capitalize()} API",
            description=f"{self.service_name} マイクロサービスのAPI",
            version=self.version,
            debug=self.debug,
        )

        # APIをマウント - 環境変数からプレフィックスを取得またはデフォルト値を使用
        api_prefix = os.getenv("API_PREFIX", f"/api/{self.service_name}")
        self.app.mount(api_prefix, self.api_router)
        self.app.include_router(self.api_router)
        logging.debug("Mounted %s API at %s", self.service_name, api_prefix)

        # ルートエンドポイント
        @self.app.get("/")
        async def root() -> dict[str, Any]:
            return {
                "message": f"Welcome to {self.service_name.capitalize()} API",
                "service": self.service_name,
                "version": self.version,
            }

        # ヘルスチェックエンドポイント
        @self.app.get("/health")
        async def health_check() -> dict[str, Any]:
            return {
                "status": "healthy",
                "service": self.service_name,
            }

        return self.app

    @staticmethod
    def get_env_var(name: str, default: str | None = None) -> str | None:
        """環境変数を取得する

        Parameters
        ----------
        name: str
            環境変数名
        default: Any
            デフォルト値

        Returns
        -------
        Any
            環境変数の値

        """
        return os.getenv(name, default)
