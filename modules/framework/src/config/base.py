import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Generic, TypeVar

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

T = TypeVar("T", bound=BaseModel)


class ConfigBase(Generic[T], ABC):
    """設定クラスの基底インターフェース"""

    @classmethod
    @abstractmethod
    def get_default(cls) -> T:
        """デフォルト設定を取得する"""

    @classmethod
    def validate(cls, config: T) -> tuple[bool, list[str]]:
        """
        設定値の検証を行う

        Parameters
        ----------
        config : T
            検証する設定値

        Returns
        -------
        tuple[bool, list[str]]
            (検証結果, エラーメッセージのリスト)

        """
        # デフォルトでは常に有効
        return True, []

    @classmethod
    def from_yaml(cls, yaml_path: str | Path) -> T:
        """YAMLファイルから設定を読み込む"""
        path = Path(yaml_path)
        if not path.exists():
            return cls.get_default()

        try:
            with path.open() as f:
                config_data = yaml.safe_load(f)

            # config_dataがNoneの場合(空のYAMLファイル)はデフォルト値を返す
            # if config_data is None:
            #     return cls.get_default()

            # Pydanticモデルを使って型変換
            model_class = cls.get_model_class()
            return model_class(**config_data)
        except Exception:

            logging.exception("Error loading config from YAML")
            return cls.get_default()
    @classmethod
    def from_yaml_data(cls, yaml_data: yaml) -> T:
        """YAMLデータから設定を読み込む"""
        config_data = yaml_data

        # config_dataがNoneの場合(空のYAMLファイル)はデフォルト値を返す
        # if config_data is None:
        #     return cls.get_default()

        # Pydanticモデルを使って型変換
        model_class = cls.get_model_class()
        return model_class(**config_data)


    @classmethod
    def from_env(cls, prefix: str = "") -> T:
        """環境変数から設定を読み込む"""
        logger = logging.getLogger(__name__)
        model_class = cls.get_model_class()

        try:
            # BaseSettingsを継承した一時クラスを作成
            class EnvSettings(BaseSettings):
                model_config = SettingsConfigDict(
                    env_prefix=prefix,
                    env_nested_delimiter="__",
                    extra="ignore",
                )

            # 環境変数から設定をロード
            env_settings = EnvSettings()
            env_dict = env_settings.model_dump() if hasattr(env_settings, "model_dump") else env_settings.dict()

            # 空ではない値のみを含む辞書を作成
            non_empty_values = {}
            for key, value in env_dict.items():
                if value is not None and not (isinstance(value, str) and value == ""):
                    non_empty_values[key] = value

            logger.debug("Loaded environment values: %s", non_empty_values)

            # 設定オブジェクトを生成 (有効な値のみ)
            return model_class(**non_empty_values) if non_empty_values else model_class()

        except Exception:
            logger.exception("Error parsing config from environment")
            return model_class()

    @classmethod
    def from_args(cls, args: dict[str, Any]) -> T:
        """コマンドライン引数から設定を読み込む"""
        logger = logging.getLogger(__name__)
        model_class = cls.get_model_class()

        try:
            # 有効な引数のみを使って設定オブジェクトを生成
            valid_args = {}

            # ネストされた引数を処理
            for key, value in args.items():
                if value is not None and not (isinstance(value, str) and value == ""):
                    parts = key.split(".")
                    current = valid_args

                    # ネストされたキーを処理
                    for i, part in enumerate(parts):
                        if i == len(parts) - 1:
                            current[part] = value  # 最終部分に値を設定
                        else:
                            if part not in current:
                                current[part] = {}
                            current = current[part]

            logger.debug("Loaded args values: %s", valid_args)

            # 設定オブジェクトを生成
            return model_class(**valid_args) if valid_args else model_class()

        except Exception:
            logger.exception("Error parsing config from arguments")
            return model_class()

    @classmethod
    def load(
        cls,
        yaml_path: str | Path | None = None,
        env_prefix: str = "",
        args: dict[str, Any] | None = None,
    ) -> T:
        """
        優先順位に従って設定をロードする

        Parameters
        ----------
        yaml_path : str | Path | None
            YAMLファイルのパス
        env_prefix : str
            環境変数のプレフィックス
        args : dict[str, Any] | None
            コマンドライン引数

        Returns
        -------
        T
            ロードされた設定

        """
        # デフォルト値から開始
        config = cls.get_default()

        # YAMLファイルから読み込み
        if yaml_path:
            try:
                yaml_config = cls.from_yaml(yaml_path)
                print(yaml_path,"-----------------", yaml_config)
                config = cls._merge_configs(config, yaml_config)
            except Exception:

                logging.exception("Failed to load config from YAML")

        # 環境変数から読み込み
        try:
            env_config = cls.from_env(env_prefix)
            config = cls._merge_configs(config, env_config)
        except Exception:

            logging.exception("Failed to load config from environment")

        # コマンドライン引数から読み込み
        if args:
            try:
                args_config = cls.from_args(args)
                config = cls._merge_configs(config, args_config)
            except Exception:

                logging.exception("Failed to load config from arguments")

        # 設定を検証
        valid, errors = cls.validate(config)
        if not valid:

            for error in errors:
                logging.error("Config validation error: %s", error)
            raise ValueError("Config validation failed: " + ", ".join(errors))

        return config

    @classmethod
    def _merge_configs(cls, base: T, override: T) -> T:
        """ベースとなる設定に上書き設定を適用する"""
        # Pydantic v2用の修正
        try:
            # 新しいPydanticでは dict() -> model_dump()
            base_dict = base.model_dump() if hasattr(base, "model_dump") else base.dict()
            override_dict = override.model_dump(exclude_none=True, exclude_unset=True) if hasattr(override, "model_dump") else override.dict(exclude_none=True, exclude_unset=True)

            # 辞書をマージ (ネストされた設定もマージする)
            cls._merge_dicts(base_dict, override_dict)

            # 設定オブジェクトに戻す
            model_class = cls.get_model_class()

            # Pydantic v2では parse_obj -> model_validate
            if hasattr(model_class, "model_validate"):
                return model_class.model_validate(base_dict)
            return model_class.model_validate(base_dict)

        except Exception:
            logging.exception("Error in _merge_configs")
            return override

    @staticmethod
    def _merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> None:
        """
        辞書を再帰的にマージする (baseを更新)

        Parameters
        ----------
        base : dict[str, Any]
            ベースとなる辞書
        override : dict[str, Any]
            上書きする辞書

        """
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                # 再帰的にマージ
                ConfigBase._merge_dicts(base[key], value)
            else:
                # 直接上書き
                base[key] = value

    @classmethod
    def get_model_class(cls) -> type[T]:
        """設定モデルクラスを取得する"""
        # このメソッドはサブクラスでオーバーライドされることを想定
        # デフォルトではget_defaultの戻り値の型を使用
        return type(cls.get_default())

    @classmethod
    def from_yaml_with_root_key(cls, yaml_path: str | Path, root_key: str) -> T:
        """
        YAMLファイルから特定のルートキー以下の設定を読み込む

        Parameters
        ----------
        yaml_path : str | Path
            YAMLファイルのパス
        root_key : str
            読み込む設定のルートキー (例: "settings")

        Returns
        -------
        T
            読み込まれた設定

        """
        path = Path(yaml_path)
        if not path.exists():
            return cls.get_default()

        try:
            with path.open() as f:
                config_data = yaml.safe_load(f)

            # 読み込んだデータをログ出力
            logging.debug("Loaded YAML data: %s", config_data)

            # config_dataがNoneの場合(空のYAMLファイル)はデフォルト値を返す
            if config_data is None:
                return cls.get_default()

            # 指定されたルートキー以下のデータを取得
            if root_key in config_data:
                root_data = config_data[root_key]
                logging.debug("Root key '%s' data: %s", root_key, root_data)
            else:
                logging.warning("Root key %s not found in YAML file", root_key)
                return cls.get_default()

            # Pydanticモデルを使って型変換
            model_class = cls.get_model_class()
            try:
                result = model_class(**root_data)
                logging.debug("Conversion successful: %s", result)
            except Exception:
                logging.exception("Model conversion error")
                # 詳細なエラー情報を出力
                import traceback
                logging.exception(traceback.format_exc())
                raise
            else:
                return result
        except Exception:
            logging.exception("Error loading config from YAML with root key %s", root_key)
            return cls.get_default()

    @classmethod
    def load_with_root_key(
        cls,
        yaml_path: str | Path | None = None,
        root_key: str = "settings",
        env_prefix: str = "",
        args: dict[str, Any] | None = None,
    ) -> T:
        """
        ルートキーを指定して優先順位に従って設定をロードする

        Parameters
        ----------
        yaml_path : str | Path | None
            YAMLファイルのパス
        root_key : str
            読み込む設定のルートキー (デフォルト: "settings")
        env_prefix : str
            環境変数のプレフィックス
        args : dict[str, Any] | None
            コマンドライン引数

        Returns
        -------
        T
            ロードされた設定

        """
        # デフォルト値から開始
        config = cls.get_default()

        # モデルクラスを取得
        model_class = cls.get_model_class()

        # YAMLから読み込み
        yaml_config = model_class()
        if yaml_path:
            try:
                yaml_config = cls.from_yaml_with_root_key(yaml_path, root_key)
                logging.debug("Loaded YAML config: %s", yaml_config)
            except Exception:
                logging.exception("Failed to load config from YAML")

        # 環境変数から読み込み
        env_config = cls.from_env(env_prefix)
        logging.debug("Loaded environment config: %s", env_config)

        # コマンドライン引数から読み込み
        args_config = model_class()
        if args:
            args_config = cls.from_args(args)
            logging.debug("Loaded args config: %s", args_config)

        # 優先順位に従ってマージ: YAML → 環境変数 → コマンドライン引数
        result = cls._merge_configs(config, yaml_config)
        result = cls._merge_configs(result, env_config)
        result = cls._merge_configs(result, args_config)

        # 設定を検証
        valid, errors = cls.validate(result)
        if not valid:
            for error in errors:
                logging.error("Config validation error: %s", error)
            raise ValueError("Config validation failed: " + ", ".join(errors))

        return result
