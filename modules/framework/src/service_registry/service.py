import importlib
import logging
import re
from pathlib import Path
from typing import Any, ClassVar, Generic, TypeVar

import yaml
from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute
from pydantic import BaseModel

from modules.framework.src.config.base import ConfigBase
from modules.framework.src.server.config import ServiceConfig

# サービス設定のための型変数
T = TypeVar("T", bound=BaseModel)


class APIInterfaceConfig(BaseModel):
    """APIインターフェース設定"""

    name: str
    router: APIRouter
    prefix: str = ""
    tags: list[str] = []
    enabled: bool = True
    is_public: bool = True  # 公開APIかどうか

    class Config:
        # 任意の型を許可する設定
        arbitrary_types_allowed = True


class BibService(Generic[T]):
    """マイクロサービスを構築するための共通フレームワーク"""

    # クラス変数
    _app: ClassVar[FastAPI | None] = None
    _config: ClassVar[ServiceConfig | None] = None
    _initialized: ClassVar[bool] = False

    # 機能とインターフェースを明確に分離
    _features: ClassVar[dict[str, Any]] = {}  # 機能のインスタンスを保持
    _public_interfaces: ClassVar[dict[str, APIInterfaceConfig]] = {}  # 公開APIインターフェース
    _internal_interfaces: ClassVar[dict[str, APIInterfaceConfig]] = {}  # 内部APIインターフェース

    # サービス固有の設定クラスとインスタンス
    _service_config_class: ClassVar[type[ConfigBase[T]] | None] = None
    _service_config: ClassVar[T | None] = None

    @classmethod
    def get_service_name(cls) -> str:
        """サービス名を取得する"""
        if cls._config and cls._config.name:
            return cls._config.name

        # クラス名からサービス名を推測 (CamelCase -> snake_case)
        name = re.sub(r"(?<!^)(?=[A-Z])", "_", cls.__name__).lower()
        if name.endswith("_service"):
            name = name[:-8]  # "_service"の部分を削除
        return name

    @classmethod
    def get_app(cls) -> FastAPI:
        """FastAPIアプリケーションを取得"""
        if cls._app is None:
            cls._app = cls._create_standard_app()
        return cls._app

    @classmethod
    def _create_standard_app(cls) -> FastAPI:
        """標準的なFastAPIアプリケーションを作成"""
        # 設定からアプリケーション情報を取得
        config = cls._config or ServiceConfig(name=cls.get_service_name())

        # FastAPIインスタンスを作成
        return FastAPI(
            title=f"{config.name} Service",
            description=config.settings.get("description", ""),
            version=config.settings.get("version", "1.0.0"),
            generate_unique_id_function=cls._generate_operation_id,  # Operation ID 生成関数を設定
        )

    @classmethod
    def _generate_operation_id(cls, route: APIRoute) -> str:
        """
        FastAPIのOperation IDを生成するヘルパー関数。

        サービス名、バージョン、パス、メソッドを含むユニークなIDを生成する。
        """
        service_name = cls.get_service_name()
        # ルーターのprefixを取得
        router_prefix = ""
        # route.parentがAPIRouterインスタンスであることを確認
        if hasattr(route, "parent") and isinstance(route.parent, APIRouter):
            router_prefix = route.parent.prefix or ""

        # パスパラメータをサニタイズ (例: {item_id} -> _item_id)
        path = re.sub(r"\{([a-zA-Z0-9_]+)\}", r"_\1_", route.path).replace("/", "_")
        # 先頭と末尾のアンダースコアを削除
        path = path.strip("_")

        # HTTPメソッドを取得し、小文字に変換
        method = route.methods.copy().pop().lower() if route.methods else "get"  # デフォルトはget

        # バージョン情報をパスから抽出 (例: /service_name/v1/...)
        version_match = re.search(r"/(v\d+)/", router_prefix)
        version = version_match.group(1) if version_match else "v1"  # デフォルトバージョン

        # Operation IDを生成
        # 例: article_collector_v1_get_articles
        # 例: exercise_v1_post_exercises
        # 例: exercise_v1_get_exercises__exercise_id_
        # 無効な文字を置き換えてOperation IDを直接生成
        return re.sub(r"[^a-zA-Z0-9_]", "_", f"{service_name}_{version}_{method}_{path}")

    @classmethod
    def register_router(cls, name: str, router: APIRouter, prefix: str = "", tags: list[str] | None = None, is_public: bool = True) -> None:
        """APIルーターを登録する基本メソッド"""
        tags = tags or []
        interface_config = APIInterfaceConfig(
            name=name,
            router=router,
            prefix=prefix,
            tags=tags,
            enabled=True,
            is_public=is_public,
        )

        # ルーターにOperation ID生成関数を設定
        router.generate_unique_id_function = cls._generate_operation_id

        # パブリックとインターナルインターフェースを分離して管理
        if is_public:
            cls._public_interfaces[name] = interface_config
            logger = logging.getLogger(__name__)
            logger.info("Registered public interface: %s at %s", name, prefix)
        else:
            cls._internal_interfaces[name] = interface_config
            logger = logging.getLogger(__name__)
            logger.info("Registered internal interface: %s at %s", name, prefix)

    @classmethod
    def register_public_router(cls, router: APIRouter, version: str = "v1", prefix: str | None = None) -> None:
        """公開APIルーターを登録する"""
        service_name = cls.get_service_name()
        router_prefix = prefix or f"/{service_name}/{version}"

        cls.register_router(
            name=f"public_{service_name}_{version}",
            router=router,
            prefix=router_prefix,
            tags=[service_name],
            is_public=True,
        )

    @classmethod
    def register_internal_router(cls, router: APIRouter, version: str = "v1", prefix: str | None = None) -> None:
        """内部APIルーターを登録する"""
        service_name = cls.get_service_name()
        router_prefix = prefix or f"/{service_name}/{version}/internal"

        cls.register_router(
            name=f"internal_{service_name}_{version}",
            router=router,
            prefix=router_prefix,
            tags=[f"{service_name}_internal"],
            is_public=False,
        )

    @classmethod
    def register_feature(cls, name: str, module_path: str, router_path: str | None = None, is_public: bool = True) -> None:
        """機能を登録する"""
        if not cls._config:
            # 設定がまだ読み込まれていない場合は一時的に保持
            cls._features[name] = {
                "module_path": module_path,
                "router_path": router_path,
                "instance": None,
                "enabled": True,
                "is_public": is_public,  # 公開/内部の明示的な指定
            }
            return

        # 設定から機能の有効/無効状態を取得
        enabled = True
        for feature_config in cls._config.features:
            if feature_config.name == name:
                enabled = feature_config.enabled
                break

        # 機能情報を保持
        cls._features[name] = {
            "module_path": module_path,
            "router_path": router_path,
            "instance": None,
            "enabled": enabled,
            "is_public": is_public,  # 公開/内部の明示的な指定
        }

    @classmethod
    def register_public_feature(cls, name: str, module_path: str, router_path: str | None = None) -> None:
        """公開APIを提供する機能を登録する"""
        cls.register_feature(name, module_path, router_path, is_public=True)

    @classmethod
    def register_internal_feature(cls, name: str, module_path: str, router_path: str | None = None) -> None:
        """内部APIを提供する機能を登録する"""
        cls.register_feature(name, module_path, router_path, is_public=False)

    @classmethod
    def enable_interface(cls, name: str, enabled: bool = True) -> bool:
        """インターフェースの有効/無効を設定する"""
        # 公開インターフェースを検索
        if name in cls._public_interfaces:
            cls._public_interfaces[name].enabled = enabled
            return True

        # 内部インターフェースを検索
        if name in cls._internal_interfaces:
            cls._internal_interfaces[name].enabled = enabled
            return True

        return False

    @classmethod
    def get_public_interfaces(cls) -> dict[str, APIInterfaceConfig]:
        """PublicAPIインターフェースを取得する"""
        result = {name: interface for name, interface in cls._public_interfaces.items() if interface.is_public and interface.enabled}
        logger = logging.getLogger(__name__)
        logger.debug("Service %s public interfaces: %s", cls.get_service_name(), list(result.keys()))

        return result

    @classmethod
    def get_internal_interfaces(cls) -> dict[str, APIInterfaceConfig]:
        """InternalAPIインターフェースを取得する"""
        result = {name: interface for name, interface in cls._internal_interfaces.items() if not interface.is_public and interface.enabled}

        logger = logging.getLogger(__name__)
        logger.debug("Service %s internal interfaces: %s", cls.get_service_name(), list(result.keys()))

        return result

    @classmethod
    def get_feature(cls, name: str) -> type | None:
        """Featureインスタンスを取得する"""
        feature_info = cls._features.get(name)
        if not feature_info or not feature_info["enabled"]:
            return None
        return feature_info["instance"]

    @classmethod
    def configure_app(cls, app: FastAPI) -> None:
        """アプリケーションをカスタマイズするためのフック (オプション)"""
        # サブクラスでオーバーライドして使用

    @classmethod
    def initialize(cls) -> None:
        """サービスの初期化処理"""
        if cls._initialized:
            return

        # サービス固有の設定をロード
        cls._load_service_config()

        # 機能のロード
        # cls.load_features()

        # 設定を取得
        settings = cls.get_settings()

        # 初期化フックを呼び出し
        if hasattr(cls, "initialize_service") and callable(cls.initialize_service):
            cls.initialize_service(settings)

        cls._initialized = True

    @classmethod
    def initialize_service(cls, settings: dict[str, Any]) -> None:
        """サービス固有の初期化処理用フック (オプション)"""
        # サブクラスでオーバーライドして使用

    @classmethod
    def get_settings(cls) -> dict[str, Any]:
        """サービス固有の設定を取得"""
        if cls._config and cls._config.settings:
            return cls._config.settings
        return {}

    @classmethod
    def get_setting(cls, key: str, default: str | None = None) -> str | None:
        """特定の設定値を取得"""
        settings = cls.get_settings()
        return settings.get(key, default)

    @classmethod
    def get_nested_setting(cls, path: str, default: str | None = None) -> str | None:
        """ドットでネストした設定値にアクセス"""
        settings = cls.get_settings()
        keys = path.split(".")

        current = settings
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default

        return current

    @classmethod
    def load_config_from_yaml(cls) -> None:
        """サービスディレクトリ内のYAMLファイルから設定をロード"""
        service_name = cls.get_service_name()

        # サービスのモジュールからパスを特定
        module = cls.__module__
        module_parts = module.split(".")

        # src.services.{service_name} の形式を想定
        min_module_parts = 3
        if len(module_parts) >= min_module_parts and module_parts[0] == "src" and module_parts[1] == "services":
            service_dir = Path(*module_parts[:-1])  # 最後の部分 (server) を除外
            config_path = Path(service_dir) / "config" / "service.yaml"

            if config_path.exists():
                try:
                    with Path.open(config_path) as f:
                        config_data = yaml.safe_load(f)
                        cls._config = ServiceConfig(**config_data)
                        return
                except Exception:
                    logging.exception("Failed to load config for service %s", service_name)

        # 設定ファイルが見つからない場合や読み込みに失敗した場合はデフォルト設定を使用
        cls._config = ServiceConfig(name=service_name)

    @classmethod
    def get_config(cls) -> ServiceConfig:
        """サービスの設定を取得"""
        if not cls._config:
            cls.load_config_from_yaml()
        return cls._config

    @classmethod
    def get_api_version(cls, module_path: str) -> str:
        """
        モジュールパスからAPIバージョンを抽出する

        例:
        - "src.services.article_collector.interfaces.api.v1.articles" → "v1"
        - "src.services.article_collector.interfaces.api.v2.articles" → "v2"
        """
        version_match = re.search(r"\.v(\d+)\.|\.v(\d+)$", module_path)
        if version_match:
            # マッチした最初のグループを返す(v1やv2など)
            return f"v{version_match.group(1) or version_match.group(2)}"
        return "v1"  # デフォルトバージョン

    # サービス固有の設定に関するメソッド

    @classmethod
    def register_config_class(cls, config_class: type[ConfigBase[T]]) -> None:
        """サービス固有の設定クラスを登録する"""
        cls._service_config_class = config_class

    @classmethod
    def _load_service_config(cls) -> None:
        """サービス固有の設定をロードする"""
        if not cls._service_config_class:
            # 設定クラスが登録されていない場合は何もしない
            return

        try:
            # サービス名を取得
            service_name = cls.get_service_name()

            # YAML設定ファイルのパスを構築
            module = cls.__module__
            module_parts = module.split(".")

            # サービスディレクトリからパスを特定
            min_module_parts = 3
            if len(module_parts) >= min_module_parts and module_parts[0] == "src" and module_parts[1] == "services":
                service_dir = Path(*module_parts[:-1])  # 最後の部分 (server) を除外
                config_path = service_dir / "config" / "service.yaml"

                if config_path.exists():
                    # サービス設定をロード (BibService._configを設定)
                    cls.load_config_from_yaml()

                    # サービス固有の設定をロード
                    env_prefix = f"{service_name.upper()}_"
                    logging.debug("Loading service config using load_with_root_key from %s", config_path)

                    # ここで明示的にload_with_root_keyを使用
                    cls._service_config = cls._service_config_class.load_with_root_key(
                        yaml_path=config_path,
                        root_key="settings",
                        env_prefix=env_prefix,
                        args=None,  # コマンドライン引数は別途適用
                    )

                    # 設定がロードされたことを確認
                    if cls._service_config:
                        logging.debug("Service config loaded successfully: %s", cls._service_config)
                else:
                    logging.warning("Config file not found: %s", config_path)
                    cls._service_config = cls._service_config_class.get_default()
            else:
                # デフォルト設定を使用
                cls._service_config = cls._service_config_class.get_default()

        except Exception:
            logging.exception("Error loading service config")
            # エラーが発生した場合はデフォルト設定を使用
            cls._service_config = cls._service_config_class.get_default()

    @classmethod
    def apply_config_args(cls, args: dict[str, Any]) -> None:
        """コマンドライン引数を設定に適用する"""
        if not cls._service_config_class or not cls._service_config:
            return

        try:
            # 既存の設定に引数を適用
            args_config = cls._service_config_class.from_args(args)
            cls._service_config = cls._service_config_class._merge_configs(
                cls._service_config,
                args_config,
            )
        except Exception:
            logging.exception("Error applying config args")

    @classmethod
    def get_service_config(cls) -> T | None:
        """サービス固有の設定を取得する"""
        logger = logging.getLogger(__name__)
        # 設定が未ロードかつ設定クラスが登録されている場合はロード
        logger.debug("Loading service config as it was not loaded yet")
        cls._load_service_config()

        return cls._service_config

    @classmethod
    def register_public_routers(cls, routers: list[str]) -> None:
        """
        公開APIルーターを一括で登録する

        Args:
            routers: ルーターパスの配列。形式: "module_path:router_variable"
                    例: ["src.services.article_collector.interfaces.api.v1.articles:public_router"]

        """
        logger = logging.getLogger(__name__)

        logger.info("Registering %d public routers for %s", len(routers), cls.get_service_name())

        for router_path in routers:
            try:
                # モジュールパスとルーター変数名を分離
                if ":" in router_path:
                    module_path, router_variable = router_path.split(":", 1)
                else:
                    module_path = router_path
                    router_variable = "router"  # デフォルト値

                logger.info("Loading public router from %s:%s", module_path, router_variable)

                # モジュールのインポート
                try:
                    module = importlib.import_module(module_path)
                    logger.info("Successfully imported module: %s", module_path)
                except ImportError:
                    logger.exception("Failed to import module %s", module_path)
                    continue

                # ルーター変数の取得
                if hasattr(module, router_variable):
                    router = getattr(module, router_variable)

                    # APIバージョンを取得
                    version = cls.get_api_version(module_path)

                    # 公開ルーターを登録
                    cls.register_public_router(router=router, version=version)
                    logger.info("Registered public router from %s:%s", module_path, router_variable)
                else:
                    logger.error("Router variable '%s' not found in module %s", router_variable, module_path)

            except Exception:
                logger.exception("Failed to register public router %s", router_path)

    @classmethod
    def register_internal_routers(cls, routers: list[str]) -> None:
        """
        内部APIルーターを一括で登録する

        Args:
            routers: ルーターパスの配列。形式: "module_path:router_variable"
                    例: ["src.services.article_collector.interfaces.api.v1.internal.sync:router"]

        """
        logger = logging.getLogger(__name__)

        logger.info("Registering %d internal routers for %s", len(routers), cls.get_service_name())

        for router_path in routers:
            try:
                # モジュールパスとルーター変数名を分離
                if ":" in router_path:
                    module_path, router_variable = router_path.split(":", 1)
                else:
                    module_path = router_path
                    router_variable = "router"  # デフォルト値

                logger.info("Loading internal router from %s:%s", module_path, router_variable)

                # モジュールのインポート"
                try:
                    module = importlib.import_module(module_path)
                    logger.info("Successfully imported module: %s", module_path)
                except ImportError:
                    logger.exception("Failed to import module %s", module_path)
                    continue

                # ルーター変数の取得
                if hasattr(module, router_variable):
                    router = getattr(module, router_variable)

                    # APIバージョンを取得
                    version = cls.get_api_version(module_path)

                    # 内部ルーターを登録
                    cls.register_internal_router(router=router, version=version)
                    logger.info("Registered internal router from %s:%s", module_path, router_variable)
                else:
                    logger.error("Router variable '%s' not found in module %s", router_variable, module_path)

            except Exception:
                logger.exception("Failed to register internal router %s", router_path)
