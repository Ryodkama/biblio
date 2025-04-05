import asyncio
import logging
from abc import ABC, abstractmethod

import uvicorn

from modules.framework.src.logging.logging_utils import get_uvicorn_log_config
from modules.framework.src.server.config import ServerConfig
from modules.framework.src.server.params import MetricsRegistry, ServerParams

logger = logging.getLogger(__name__)


class ServerActivatorBase(ABC):
    """サーバーアクティベータの基底クラス"""

    def __init__(
        self,
        metrics_registry: MetricsRegistry | None = None,
        server_config: ServerConfig | None = None,
        shutdown_event: asyncio.Event | None = None,
    ) -> None:
        """初期化"""
        self.metrics_registry = metrics_registry
        self.server_config = server_config
        self.shutdown_event = shutdown_event or asyncio.Event()
        self.logger = logger
        self._active_servers = set()  # アクティブなサーバーを追跡

    async def activate(self, params: ServerParams) -> None:
        """サーバーをアクティブ化する"""
        server_type = self.__class__.__name__.replace("Activator", "")
        server_id = f"{server_type}_{params.host}_{params.port}"
        self.logger.info("Activating %s server on %s:%d", server_type, params.host, params.port)

        try:
            # 依存関係の設定
            await self._setup_dependencies(params)

            # ロギングの設定
            self._setup_logging(params)

            # サーバーの起動
            server_task = asyncio.create_task(self._run_server(params))
            params.set_server_task(server_task)

            # アクティブなサーバーリストに追加
            self._active_servers.add(server_id)

            self.logger.info(
                "%s server activated successfully on %s:%s",
                server_type,
                params.host,
                params.port,
            )

            # サーバータスクの完了を待機
            try:
                await server_task
            except asyncio.CancelledError:
                self.logger.info("%s server task cancelled", server_type)
            finally:
                # サーバーリストから削除
                if server_id in self._active_servers:
                    self._active_servers.remove(server_id)
                    self.logger.info("Removed %s from active servers", server_id)

        except Exception:
            self.logger.exception("Failed to activate %s server", server_type)
            params.stop_server()

            # エラー時もサーバーリストから削除を確実に行う
            if server_id in self._active_servers:
                self._active_servers.remove(server_id)

            raise

    async def _setup_dependencies(self, params: ServerParams) -> None:
        """依存関係のセットアップを行う"""
        # データベース接続のセットアップ(必要に応じて)
        if self.server_config and self.server_config.database.enabled:
            # データベース接続処理(実装は省略)
            db_connection = None
            params.register_dependency("database", db_connection)

        # Redisのセットアップ(必要に応じて)
        if self.server_config and self.server_config.redis_enabled:
            # Redis接続処理(実装は省略)
            redis_connection = None
            params.register_dependency("redis", redis_connection)

    def _setup_logging(self, params: ServerParams) -> None:
        """ロギングのセットアップを行う"""
        log_level = params.server_config.log_level.lower() if params.server_config else "info"

        # ロガーの設定
        server_logger = logging.getLogger(f"server.{self.__class__.__name__}")
        server_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    @abstractmethod
    async def _run_server(self, params: ServerParams) -> None:
        """サーバーを実行する(サブクラスで実装)"""

    async def _wait_for_shutdown(self, params: ServerParams) -> None:
        """シャットダウンイベントを待機する"""
        await params.shutdown_event.wait()
        server_type = self.__class__.__name__.replace("Activator", "")
        self.logger.info("Shutdown event received for %s server", server_type)
        params.stop_server()


class PublicServerActivator(ServerActivatorBase):
    """公開サーバー用アクティベータ"""

    async def _run_server(self, params: ServerParams) -> None:
        """公開サーバーを実行する"""
        app_instance = params.app_instance

        if not app_instance:
            raise ValueError("App instance not found for public server")

        # ログレベルとカラー設定の取得
        log_level = params.server_config.log_level.lower() if params.server_config else "info"
        enable_colors = True  # デフォルトでカラーを有効化

        # ログ設定
        log_config = get_uvicorn_log_config(log_level, enable_colors)

        # UvicornConfigクラスの設定
        config = uvicorn.Config(
            app=app_instance,
            host=params.host,
            port=params.port,
            log_level=log_level,
            timeout_keep_alive=60,  # デフォルトタイムアウト
            workers=params.server_config.workers if params.server_config else 1,
            log_config=log_config,  # カスタムログ設定を使用
        )

        # Uvicornサーバーの作成
        server = uvicorn.Server(config=config)

        self.logger.info("Starting public server on %s:%s", params.host, params.port)

        # シャットダウンイベントを監視するタスク
        shutdown_task = asyncio.create_task(self._wait_for_shutdown(params))

        try:
            # サーバーの実行
            await server.serve()
        except asyncio.CancelledError:
            self.logger.info("Public server cancelled")
        finally:
            # シャットダウンイベント監視タスクのキャンセル
            shutdown_task.cancel()


class InternalServerActivator(ServerActivatorBase):
    """内部サーバー用アクティベータ"""

    async def _run_server(self, params: ServerParams) -> None:
        """内部サーバーを実行する"""
        app_instance = params.app_instance

        if not app_instance:
            raise ValueError("App instance not found for internal server")

        # ログレベルとカラー設定の取得
        log_level = params.server_config.log_level.lower() if params.server_config else "info"
        enable_colors = True  # デフォルトでカラーを有効化

        # ログ設定
        log_config = get_uvicorn_log_config(log_level, enable_colors)

        # UvicornConfigクラスの設定
        config = uvicorn.Config(
            app=app_instance,
            host=params.host,
            port=params.port,
            log_level=log_level,
            timeout_keep_alive=60,  # デフォルトタイムアウト
            workers=params.server_config.workers if params.server_config else 1,
            log_config=log_config,  # カスタムログ設定を使用
        )

        # Uvicornサーバーの作成
        server = uvicorn.Server(config=config)

        self.logger.info("Starting internal server on %s:%s", params.host, params.port)

        # シャットダウンイベントを監視するタスク
        shutdown_task = asyncio.create_task(self._wait_for_shutdown(params))

        try:
            # サーバーの実行
            await server.serve()
        except asyncio.CancelledError:
            self.logger.info("Internal server cancelled")
        finally:
            # シャットダウンイベント監視タスクのキャンセル
            shutdown_task.cancel()
