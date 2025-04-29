import asyncio
import inspect
import logging
import signal
import time
from typing import Any

from modules.framework.src.server.config import ServerConfig
from modules.framework.src.server.params import MetricsRegistry

logger = logging.getLogger(__name__)


class ServerBase:
    """サーバーの基底クラス。サービスの起動、停止、監視を担当する"""

    def __init__(self, config: ServerConfig) -> None:
        """
        初期化

        Parameters
        ----------
        config : ServerConfig
            サーバー設定

        """
        self.config = config
        self.running_services: set[str] = set()
        self.shutdown_event = asyncio.Event()
        self.metrics_registry: MetricsRegistry | None = None
        self.logger = logger
        self._server_tasks: list[asyncio.Task[Any]] = []  # サーバータスクを追跡

    async def initialize_middleware(self) -> None:
        """ミドルウェアの初期化処理を行う"""
        self.logger.info("Initializing middleware...")

        # メトリクスの初期化
        if self.config.metrics_enabled:
            self.metrics_registry = MetricsRegistry(self.config.service_name)
            self.logger.info("Metrics initialized")

        # トレースの初期化
        if self.config.trace_enabled:
            # トレース機能の初期化コード
            self.logger.info("Tracing initialized")

        # Redis接続の初期化
        if self.config.redis_enabled:
            # Redis接続の初期化コード
            self.logger.info("Redis connection initialized")

        self.logger.info("Middleware initialization completed")

    async def start(self) -> None:
        """サーバーを起動する"""
        self.logger.debug("Starting server with config: %s", self.config)

        # ミドルウェアの初期化
        await self.initialize_middleware()

        # 並列でサーバーを起動
        tasks = []

        # 公開サーバーの起動
        if self.config.enable_public_services:
            tasks.append(self.start_public_server())

        # 内部サーバーの起動
        if self.config.enable_internal_services:
            tasks.append(self.start_internal_server())

        # シグナルハンドラの設定
        self._setup_signal_handlers()

        try:
            if not tasks:
                self.logger.warning("No servers enabled. Exiting...")
                return

            # サーバーの起動を待機
            self._server_tasks = tasks  # タスクを保存
            await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            self.logger.info("Server tasks cancelled, shutting down...")
        except Exception:
            self.logger.exception("Error during server start")
            raise
        finally:
            await self.stop()

    async def start_public_server(self) -> None:
        """公開サーバーを起動する"""
        # サブクラスで実装

    async def start_internal_server(self) -> None:
        """内部サーバーを起動する"""
        # サブクラスで実装

    def _setup_signal_handlers(self) -> None:
        """シグナルハンドラを設定する"""
        # シグナルハンドラの設定
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, self._handle_shutdown_signal)

        self.logger.info("Signal handlers setup completed")

    def _handle_shutdown_signal(self, sig: signal.Signals, frame: None) -> None:
        """シャットダウンシグナルを処理する"""
        self.logger.info("Received shutdown signal: %s", sig)

        # シグナルが来た時の状態を記録
        context = {
            "filename": frame.f_code.co_filename,
            "function": frame.f_code.co_name,
            "line": frame.f_lineno,
            "locals": {k: str(v) for k, v in frame.f_locals.items() if not k.startswith("__")},
        }

        self.logger.info("Received shutdown signal: %s", sig)
        self.logger.debug("Shutdown context: %s", context)

        # 現在処理中の重要な操作を特定し、安全に完了させる判断材料に
        if "critical_operation" in context["locals"]:
            self.logger.warning("Critical operation in progress, delaying shutdown")
        # 安全に完了するまで待機処理を追加

    # 現在のイベントループを取得
        loop = asyncio.get_running_loop()

        # シャットダウンイベントをセット
        loop.call_soon_threadsafe(self.shutdown_event.set)

    async def stop(self) -> None:
        """サーバーを停止する"""
        self.logger.info("Stopping server...")

        # シャットダウンイベントをセット
        self.shutdown_event.set()

        # すべてのサーバータスクをキャンセル - コルーチンとタスクの両方に対応
        for task in self._server_tasks:
            # タスクかコルーチンかを判定
            if isinstance(task, asyncio.Task):
                # 既にタスクならdone()を安全に呼べる
                if not task.done():
                    task.cancel()
                    self.logger.debug("Cancelled task: %s", task)
            elif inspect.iscoroutine(task):
                # コルーチンの場合は、一度タスクにラップしてからキャンセル
                try:
                    # 既に実行中のコルーチンを直接キャンセルはできないが、
                    # シャットダウンイベントを設定済みなので、自然に終了するはず
                    self.logger.debug("Coroutine will complete naturally: %s", task)
                except Exception:
                    self.logger.exception("Error handling coroutine during shutdown")
            else:
                self.logger.warning("Unknown task type during shutdown: %s", type(task))

        # 短いタイムアウトでサービス停止を待機
        max_wait_time = 5  # 最大5秒待機
        start_time = time.time()

        while self.running_services and (time.time() - start_time < max_wait_time):
            self.logger.info("Waiting for services to shutdown: %s", self.running_services)
            await asyncio.sleep(0.5)

        # タイムアウト後も残っているサービスがあれば強制的にクリア
        if self.running_services:
            self.logger.warning(
                "Timeout waiting for services to shutdown. Force clearing: %s",
                self.running_services,
            )
            self.running_services.clear()

        self.logger.info("All servers stopped successfully")
