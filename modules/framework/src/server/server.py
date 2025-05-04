import asyncio  # asyncioをインポート
import importlib
import logging
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from modules.framework.src.server.activator import InternalServerActivator, PublicServerActivator, ServerActivatorBase
from modules.framework.src.server.base import ServerBase
from modules.framework.src.server.config import ServerConfig
from modules.framework.src.server.params import ServerParams
from modules.framework.src.service_registry.registry import ServiceRegistry

logger = logging.getLogger(__name__)


class Server(ServerBase):
    """サーバーの主要実装クラス"""

    def __init__(self, config: ServerConfig) -> None:
        """サーバーインスタンスを初期化する"""
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.running_services: set[str] = set()  # 実行中のサービスを追跡
        self.shutdown_event = asyncio.Event()  # シャットダウンイベント
        self.metrics_registry = None  # メトリクスレジストリ (オプション)
        self._options: dict[str, Any] = {}  # コマンドラインオプションを保持

    @classmethod
    async def create(cls, config_path: str | Path | None = None) -> "Server":
        """サーバーインスタンスを作成する"""
        # 設定の読み込み
        config = cls._load_config(config_path)

        # サーバーインスタンスの作成
        return cls(config)

    @staticmethod
    def _load_config(config_path: str | Path | None = None) -> ServerConfig:
        """設定を読み込む"""
        if config_path is None:
            # デフォルトの設定ファイルパスを探索
            potential_paths = [
                Path("config/server.yaml"),
                Path("config/config.yaml"),
                Path("server.yaml"),
                Path("config.yaml"),
            ]

            for path in potential_paths:
                if path.exists():
                    config_path = path
                    break

        if config_path and Path(config_path).exists():
            # 設定ファイルが存在する場合はそれを読み込む
            return ServerConfig.from_yaml(config_path)
        # 設定ファイルが存在しない場合は環境変数から読み込む
        logger.warning(
            "Config file not found: %s. Using environment variables.",
            config_path,
        )
        return ServerConfig.from_env()

    def load_service_configs(self) -> None:
        """すべてのサービスの設定を読み込む"""
        # 登録されたすべてのサービスに対して設定を読み込む
        for service_name, service_class in ServiceRegistry.get_all_services().items():
            # サービスに設定を読み込ませる
            service_class.load_config_from_yaml()

            # 設定が読み込まれたことをログに記録
            if service_class.get_config():
                logger.info("Loaded configuration for service: %s", service_name)
            else:
                logger.warning("Failed to load configuration for service: %s", service_name)

    def _initialize_services(self) -> None:
        """サービスを初期化する"""
        initialized_services = set()

        # 依存関係順にサービスを初期化
        startup_order = ServiceRegistry.get_service_startup_order()

        for service_name in startup_order:
            service_class = ServiceRegistry.get_service(service_name)
            if not service_class:
                self.logger.warning("Service %s not found in registry", service_name)
                continue

            service_config = service_class.get_config()
            if not service_config:
                self.logger.warning("No configuration found for service %s", service_name)
                continue

            # コマンドラインオプションで特定のサービスが指定されている場合、そのサービスのみを初期化
            if "services" in self._options and service_name not in self._options["services"]:
                self.logger.debug("Service %s not in specified services, skipping initialization", service_name)
                continue

            # 有効なサービスのみを初期化
            if (self.config.enable_public_services and service_config.public_enabled) or (self.config.enable_internal_services and service_config.internal_enabled):
                # 既に初期化済みかチェック
                if service_name in initialized_services:
                    self.logger.debug("Service %s already initialized", service_name)
                    continue

                # サービスを初期化
                service_class.initialize()
                initialized_services.add(service_name)

                self.logger.info("Service %s initialized", service_name)

                # インターフェース情報をログに出力
                public_interfaces = service_class.get_public_interfaces()
                internal_interfaces = service_class.get_internal_interfaces()

                self.logger.info(
                    "Service %s has %s public interfaces and %s internal interfaces",
                    service_name,
                    len(public_interfaces),
                    len(internal_interfaces),
                )

                for name in public_interfaces:
                    self.logger.debug("Public interface: %s", name)

                for name in internal_interfaces:
                    self.logger.debug("Internal interface: %s", name)

        self.logger.info("Initialized %s services", len(initialized_services))

    async def start_public_server(self) -> None:
        """公開サーバーを起動する"""
        self.logger.info("Starting public server...")

        # 有効なサービスを取得
        public_services = []
        for service_name, service_class in ServiceRegistry.get_all_services().items():
            if service_class.get_config() and service_class.get_config().public_enabled:
                public_services.append((service_name, service_class))

        if not public_services:
            self.logger.info("No public services enabled")
            return

        # 公開APIアプリケーションの作成
        public_app = FastAPI(
            title=f"{self.config.service_name} Public API",
            description="Public API endpoints for all services",
            version="1.0.0",
        )

        # CORS設定
        public_app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        public_app.state.config = service_class.get_config()

        public_app.state.config = {}

        public_app.state.server_config = self.config

        # CORS設定
        public_app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # 依存関係順にサービスを初期化し、ルーターを収集
        startup_order = ServiceRegistry.get_service_startup_order()

        for service_name in startup_order:
            service_class = ServiceRegistry.get_service(service_name)
            if not service_class or not service_class.get_config():
                continue

            service_config = service_class.get_config()

            # サービスが公開用に有効化されているかチェック
            if not service_config.public_enabled:
                self.logger.debug("Service %s is not public enabled, skipping public router mounting", service_name)
                continue  # 有効化されていなければスキップ

            # サービスの初期化 (これは_initialize_servicesで既に実行済み)
            public_app.state.config[service_name] = service_class.get_service_config()  # _initialize_servicesで設定済み

            # 公開ルーターを収集
            for interface_name, interface in service_class.get_public_interfaces().items():
                if interface.enabled:
                    public_app.include_router(
                        interface.router,
                        prefix=interface.prefix,
                        tags=interface.tags,
                    )
                    self.logger.info("Mounted public router %s at %s", interface_name, interface.prefix)

        # 公開サーバー用のActivatorを作成
        host = self.config.public_host
        port = self.config.public_port

        # アクティブ化パラメータを作成
        params = ServerParams(
            server_config=self.config,
            app_instance=public_app,
            host=host,
            port=port,
            shutdown_event=self.shutdown_event,
        )

        # PublicServerActivatorを使用してサーバーを起動
        activator = PublicServerActivator(
            metrics_registry=self.metrics_registry,
            server_config=self.config,
            shutdown_event=self.shutdown_event,
        )

        # 実行中サーバーに追加 - シャットダウン用に一貫した識別子を使用
        self.running_services.add("public_server")

        # サーバーのアクティブ化
        try:
            await activator.activate(params)
        except Exception:
            self.logger.exception("Error activating public server")
        finally:
            # サーバーリストから確実に削除
            if "public_server" in self.running_services:
                self.running_services.remove("public_server")
                self.logger.info("Removed public_server from running services")

    async def start_internal_server(self) -> None:
        """内部サーバーを起動する"""
        self.logger.info("Starting internal server...")

        # 有効なサービスを取得
        internal_services = []
        for service_name, service_class in ServiceRegistry.get_all_services().items():
            if service_class.get_config() and service_class.get_config().internal_enabled:
                internal_services.append((service_name, service_class))

        if not internal_services:
            self.logger.info("No internal services enabled")
            return

        # 内部APIアプリケーションの作成
        internal_app = FastAPI(
            title=f"{self.config.service_name} Internal API",
            description="Internal API endpoints for all services",
            version="1.0.0",
        )

        internal_app.state.config = {}
        internal_app.state.server_config = self.config

        # CORS設定
        internal_app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # 依存関係順にサービスを初期化し、ルーターを収集
        startup_order = ServiceRegistry.get_service_startup_order()

        for service_name in startup_order:
            service_class = ServiceRegistry.get_service(service_name)
            if not service_class or not service_class.get_config():
                continue

            service_config = service_class.get_config()

            # サービスが内部用に有効化されているかチェック
            if not service_config.internal_enabled:
                self.logger.debug("Service %s is not internal enabled, skipping internal router mounting", service_name)
                continue  # 有効化されていなければスキップ

            # サービスの初期化 (これは_initialize_servicesで既に実行済み)
            internal_app.state.config[service_name] = service_class.get_service_config()  # _initialize_servicesで設定済み

            # 内部ルーターを収集
            for interface_name, interface in service_class.get_internal_interfaces().items():
                if interface.enabled:
                    internal_app.include_router(
                        interface.router,
                        prefix=interface.prefix,
                        tags=interface.tags,
                    )
                    self.logger.debug("Mounted internal router %s at %s", interface_name, interface.prefix)

        # 内部サーバー用のActivatorを作成
        host = self.config.internal_host
        port = self.config.internal_port

        # アクティブ化パラメータを作成
        params = ServerParams(
            server_config=self.config,
            app_instance=internal_app,
            host=host,
            port=port,
            shutdown_event=self.shutdown_event,
        )

        # InternalServerActivatorを使用してサーバーを起動
        activator = InternalServerActivator(
            metrics_registry=self.metrics_registry,
            server_config=self.config,
            shutdown_event=self.shutdown_event,
        )

        # 実行中サーバーに追加 - シャットダウン用に一貫した識別子を使用
        self.running_services.add("internal_server")

        # サーバーのアクティブ化
        try:
            await activator.activate(params)
        except Exception:
            self.logger.exception("Error activating internal server")
        finally:
            # サーバーリストから確実に削除
            if "internal_server" in self.running_services:
                self.running_services.remove("internal_server")
                self.logger.info("Removed internal_server from running services")

    async def _activate_service(self, service_name: str, activator: ServerActivatorBase, params: ServerParams, is_public: bool) -> None:
        """サービスをアクティブ化する"""
        try:
            service_type = "public" if is_public else "internal"
            self.logger.info("Starting %s service: %s", service_type, service_name)

            # サービスのアクティブ化
            await activator.activate(params)

            self.logger.info("%s service %s started successfully", service_type.capitalize(), service_name)

            # シャットダウンイベントの待機
            await params.shutdown_event.wait()

            self.logger.info("Shutdown event received for %s service: %s", service_type, service_name)
        except Exception:
            self.logger.exception("Error running %s", service_name)
            # シャットダウンイベントをセットしてすべてのサービスを停止
            params.shutdown_event.set()
            self.shutdown_event.set()
            raise
        finally:
            # 実行中サービスから削除
            service_key = service_name if is_public else f"internal_{service_name}"
            if service_key in self.running_services:
                self.running_services.remove(service_key)

    async def start_with_options(self, options: dict[str, Any] | None = None) -> None:
        """オプションを指定してサーバーを起動する"""
        if options:
            # オプションをインスタンス変数に保持
            self._options = options
            # オプションに基づいて設定を上書き
            self._apply_options(options)

        # サービスの設定を読み込む
        self.load_service_configs()

        # サービスの依存関係を検証
        errors = ServiceRegistry.validate_dependencies()
        if errors:
            for error in errors:
                self.logger.error(error)
            raise ValueError("Service dependencies validation failed")

        # サービスを初期化
        self._initialize_services()

        # サーバーを起動
        await self.start()

    def _apply_options(self, options: dict[str, Any]) -> None:
        """オプションを設定に適用する"""
        # デバッグモード
        if "debug" in options:
            self.config.debug = options["debug"]

        # ログレベル
        if "log_level" in options:
            self.config.log_level = options["log_level"]

        # 有効化するサービス
        if "services" in options:
            enabled_services = options["services"]
            # ServiceRegistryから登録済みのサービスを取得して設定を更新

            registry_services = ServiceRegistry.get_all_services()

            for service_name, service_class in registry_services.items():
                service_config = service_class.get_config()
                if service_config:
                    is_enabled = service_name in enabled_services
                    service_config.public_enabled = is_enabled
                    service_config.internal_enabled = is_enabled
                    self.logger.info("Service %s enabled: %s", service_name, is_enabled)

        # 公開サービスの有効化/無効化
        if "enable_public" in options:
            self.config.enable_public_services = options["enable_public"]

        # 内部サービスの有効化/無効化
        if "enable_internal" in options:
            self.config.enable_internal_services = options["enable_internal"]

        # ワーカー数
        if "workers" in options:
            self.config.workers = options["workers"]

        # メトリクスの有効化/無効化
        if "metrics" in options:
            self.config.metrics_enabled = options["metrics"]

        # トレースの有効化/無効化
        if "trace" in options:
            self.config.trace_enabled = options["trace"]

    @staticmethod
    async def run(config_path: str | Path | None = None, options: dict[str, Any] | None = None) -> None:
        """サーバーを実行する"""
        # サービスの検出
        discover_services()

        # サーバーインスタンスの作成
        server = await Server.create(config_path)

        # サーバーの起動
        await server.start_with_options(options)


def discover_services() -> None:
    """src/server/services.py から登録されたサービスを読み込む"""
    logger = logging.getLogger(__name__)

    try:
        # services.py モジュールをインポート
        services_module = importlib.import_module("src.server.services")

        # SERVICES リストからサービスモジュールを読み込む
        for module_path in getattr(services_module, "SERVICES", []):
            try:
                # このときデコレータが実行される
                importlib.import_module(module_path)
                logger.info("Loaded service module: %s", module_path)
            except ImportError:
                logger.exception("Failed to import service module %s", module_path)

        # 既にインポート済みのサービスについては何もしない
        # デコレータが既に実行されているはず
        imported_services = getattr(services_module, "IMPORTED_SERVICES", [])
        if imported_services:
            logger.info("Found %d directly imported services", len(imported_services))

    except ImportError:
        logger.exception("Failed to import src.server.services module. No services will be loaded.")
