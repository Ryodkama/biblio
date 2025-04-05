import asyncio
import inspect
import logging
from typing import Any

from fastapi import FastAPI

from modules.framework.src.server.config import ServerConfig

logger = logging.getLogger(__name__)


class MetricsRegistry:
    """メトリクス登録レジストリ(簡易実装)"""

    def __init__(self, service_name: str) -> None:
        self.service_name = service_name
        self.metrics = {}

    def get_metric(self, name: str) -> dict[str, Any] | None:
        return self.metrics.get(name)


class ServerParams:
    """サーバーのアクティブ化パラメータ"""

    def __init__(
        self,
        server_config: ServerConfig,
        app_instance: FastAPI,
        host: str,
        port: int,
        shutdown_event: asyncio.Event | None = None,
    ) -> None:
        """初期化"""
        self.server_config = server_config
        self.app_instance = app_instance
        self.host = host
        self.port = port
        self.shutdown_event = shutdown_event or asyncio.Event()
        self._server_task: asyncio.Task | None = None
        self._dependencies: dict[str, Any] = {}
        self._logger = logger
        self._server_id = f"{host}:{port}"

    def register_dependency(self, name: str, instance: object) -> None:
        """依存関係を登録する"""
        self._dependencies[name] = instance

    def get_dependency(self, name: str, default: object | None = None) -> object | None:
        """依存関係を取得する"""
        return self._dependencies.get(name, default)

    def set_server_task(self, task: asyncio.Task) -> None:
        """サーバータスクを設定する - タスクまたはコルーチンを安全に処理"""
        # タスクであればそのまま設定
        if isinstance(task, asyncio.Task):
            self._server_task = task
        # コルーチンならタスクに変換
        elif inspect.iscoroutine(task):
            self._logger.debug("Converting coroutine to task: %s", task)
            try:
                # 現在のイベントループを取得
                loop = asyncio.get_running_loop()
                self._server_task = loop.create_task(task)
            except RuntimeError:
                self._logger.warning("No running event loop, using new one for task creation")
                self._server_task = asyncio.create_task(task)
        else:
            # それ以外はそのまま設定(通常はここに来ないはず)
            self._logger.warning("Unknown task type: %s", type(task))
            self._server_task = task

    def stop_server(self) -> None:
        """サーバーを停止する"""
        try:
            self._logger.info("Stopping server %s", self._server_id)

            # タスクをキャンセル
            if self._server_task:
                if isinstance(self._server_task, asyncio.Task) and not self._server_task.done():
                    self._server_task.cancel()
                    self._logger.info("Cancelled server task for %s", self._server_id)
                elif inspect.iscoroutine(self._server_task):
                    self._logger.warning("Server task is a coroutine, cannot cancel directly: %s", self._server_id)
                else:
                    self._logger.debug("Server task already done or unknown type: %s", type(self._server_task))

            # シャットダウンイベントをセット
            if not self.shutdown_event.is_set():
                self.shutdown_event.set()
                self._logger.info("Set shutdown event for %s", self._server_id)

        except Exception:
            self._logger.exception("Error stopping server %s", self._server_id)
