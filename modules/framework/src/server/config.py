import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class FeatureConfig(BaseModel):
    """機能の設定"""

    name: str
    module_path: str
    enabled: bool = True
    router_path: str | None = None
    settings: dict[str, Any] = Field(default_factory=dict)


class ServiceConfig(BaseModel):
    """サービスごとの設定"""

    name: str
    public_enabled: bool = False
    internal_enabled: bool = False
    timeout: int = 60
    log_level: str = "info"
    endpoints: list[dict[str, Any]] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    settings: dict[str, Any] = Field(default_factory=dict)
    # 機能リスト
    features: list[FeatureConfig] = Field(default_factory=list)

    @classmethod
    def from_yaml(cls, file_path: str | Path) -> "ServiceConfig":
        """YAMLファイルから設定を読み込む"""
        import yaml

        path = Path(file_path)
        if not path.exists():
            return cls(name=path.stem)

        with Path.open(path) as f:
            config_data = yaml.safe_load(f)

        return cls(**config_data)


class DatabaseConfig(BaseModel):
    """データベース接続設定"""

    host: str = "localhost"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "mydb"
    charset: str = "utf8mb4"
    pool_size: int = 5
    max_overflow: int = 10
    pool_timeout: int = 30
    pool_recycle: int = 1800
    enabled: bool = True


class RedisConfig(BaseModel):
    """Redisの設定"""

    host: str = "localhost"
    port: int = 6379
    db: int = 0
    password: str | None = None
    enabled: bool = False


class ServerConfig(BaseModel):
    """サーバー全体の設定"""

    service_name: str = "biblio"
    environment: str = "development"
    debug: bool = False
    log_level: str = "info"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # サーバー設定
    public_host: str = "127.0.0.1"
    public_port: int = 8000
    internal_host: str = "127.0.0.1"
    internal_port: int = 9000

    # サービス設定
    services: list[str] = Field(default_factory=list)

    # DB設定
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)

    # Redis設定
    redis: RedisConfig = Field(default_factory=RedisConfig)

    # サービス有効化
    enable_public_services: bool = True
    enable_internal_services: bool = True

    # ミドルウェア設定
    metrics_enabled: bool = False
    trace_enabled: bool = False
    redis_enabled: bool = False

    # CORS設定
    cors_origins: list[str] = Field(default_factory=list)
    cors_headers: list[str] = Field(default_factory=list)

    # その他の設定
    workers: int = 1

    @classmethod
    def from_yaml(cls, yaml_path: str | Path) -> "ServerConfig":
        """YAMLファイルから設定を読み込む"""
        import yaml

        path = Path(yaml_path)
        if not path.exists():
            raise FileNotFoundError("Config file not found: ", path)

        with Path.open(path) as f:
            config_data = yaml.safe_load(f)

        return cls.model_validate(config_data)

    @classmethod
    def from_env(cls) -> "ServerConfig":
        """環境変数から設定を読み込む"""
        # デフォルト設定を作成
        config = cls()

        # 環境変数の読み込み
        config.service_name = os.getenv("SERVICE_NAME", config.service_name)
        config.environment = os.getenv("ENVIRONMENT", config.environment)
        config.debug = os.getenv("DEBUG", "false").lower() in ("true", "1", "yes")
        config.log_level = os.getenv("LOG_LEVEL", config.log_level)

        # サーバー設定の上書き
        config.public_host = os.getenv("PUBLIC_HOST", config.public_host)
        config.public_port = int(os.getenv("PUBLIC_PORT", str(config.public_port)))
        config.internal_host = os.getenv("INTERNAL_HOST", config.internal_host)
        config.internal_port = int(os.getenv("INTERNAL_PORT", str(config.internal_port)))

        # サービス有効化の上書き
        config.enable_public_services = os.getenv("ENABLE_PUBLIC_SERVICES", "true").lower() in ("true", "1", "yes")
        config.enable_internal_services = os.getenv("ENABLE_INTERNAL_SERVICES", "true").lower() in ("true", "1", "yes")

        # ワーカー数の上書き
        if os.getenv("WORKERS"):
            config.workers = int(os.getenv("WORKERS"))

        # データベース設定の上書き
        config.database.host = os.getenv("DB_HOST", config.database.host)
        config.database.port = int(os.getenv("DB_PORT", str(config.database.port)))
        config.database.user = os.getenv("DB_USER", config.database.user)
        config.database.password = os.getenv("DB_PASSWORD", config.database.password)
        config.database.database = os.getenv("DB_NAME", config.database.database)
        config.database.enabled = os.getenv("DB_ENABLED", "true").lower() in ("true", "1", "yes")

        # Redis設定の上書き
        config.redis.host = os.getenv("REDIS_HOST", config.redis.host)
        config.redis.port = int(os.getenv("REDIS_PORT", str(config.redis.port)))
        config.redis.password = os.getenv("REDIS_PASSWORD", config.redis.password)
        config.redis.enabled = os.getenv("REDIS_ENABLED", "false").lower() in ("true", "1", "yes")

        # ミドルウェア設定の上書き
        config.metrics_enabled = os.getenv("METRICS_ENABLED", "false").lower() in ("true", "1", "yes")
        config.trace_enabled = os.getenv("TRACE_ENABLED", "false").lower() in ("true", "1", "yes")
        config.redis_enabled = config.redis.enabled

        return config

    @classmethod
    def from_args(cls, args: dict[str, Any]) -> "ServerConfig":
        """コマンドライン引数から設定を読み込む"""
        # デフォルト設定を作成
        config = cls()

        # 引数の適用
        if "service_name" in args:
            config.service_name = args["service_name"]

        if "debug" in args:
            config.debug = args["debug"]

        if "log_level" in args:
            config.log_level = args["log_level"]

        # サーバー設定の上書き
        if "public_host" in args:
            config.public_host = args["public_host"]
        if "public_port" in args:
            config.public_port = args["public_port"]
        if "internal_host" in args:
            config.internal_host = args["internal_host"]
        if "internal_port" in args:
            config.internal_port = args["internal_port"]

        # サービス有効化の上書き
        if "enable_public" in args:
            config.enable_public_services = args["enable_public"]
        if "enable_internal" in args:
            config.enable_internal_services = args["enable_internal"]

        # サービスリストの上書き
        if "services" in args:
            config.services = args["services"]

        # ワーカー数の上書き
        if "workers" in args:
            config.workers = args["workers"]

        # ミドルウェア設定の上書き
        if "metrics" in args:
            config.metrics_enabled = args["metrics"]
        if "trace" in args:
            config.trace_enabled = args["trace"]

        return config


class ServerConfigLoader:
    """ServerConfigのローダー実装"""

    @staticmethod
    def load(
        yaml_path: str | Path | None = None,
        env: bool = True,
        args: dict[str, Any] | None = None,
    ) -> ServerConfig:
        """
        優先順位に従って設定をロードする

        Parameters
        ----------
        yaml_path : str | Path, optional
            YAMLファイルのパス
        env : bool, optional
            環境変数から読み込むかどうか
        args : Dict[str, Any], optional
            コマンドライン引数

        Returns
        -------
        ServerConfig
            ロードされた設定

        """
        # デフォルト値を取得
        config = ServerConfig()

        # YAMLファイルから読み込み
        if yaml_path:
            try:
                yaml_config = ServerConfig.from_yaml(yaml_path)
                config = ServerConfigLoader._merge_configs(config, yaml_config)
            except Exception:
                import logging

                logging.exception("Failed to load config from YAML")

        # 環境変数から読み込み
        if env:
            try:
                env_config = ServerConfig.from_env()
                config = ServerConfigLoader._merge_configs(config, env_config)
            except Exception:
                import logging

                logging.exception("Failed to load config from environment")

        # コマンドライン引数から読み込み
        if args:
            try:
                args_config = ServerConfig.from_args(args)
                config = ServerConfigLoader._merge_configs(config, args_config)
            except Exception:
                import logging

                logging.exception("Failed to load config from arguments")

        return config

    @staticmethod
    def _merge_configs(base: ServerConfig, override: ServerConfig) -> ServerConfig:
        """ベースとなる設定に上書き設定を適用する"""
        # 辞書に変換して非Noneフィールドを上書き
        base_dict = base.dict()
        override_dict = override.dict(exclude_none=True, exclude_unset=True)

        # 辞書をマージ (ネストされた設定もマージする)
        for key, value in override_dict.items():
            if value is not None:
                if isinstance(value, dict) and key in base_dict and isinstance(base_dict[key], dict):
                    # 内部辞書をマージする
                    for k, v in value.items():
                        if v is not None:
                            base_dict[key][k] = v
                else:
                    base_dict[key] = value

        # 設定オブジェクトに戻す
        return ServerConfig.parse_obj(base_dict)
