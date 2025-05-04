from pydantic import BaseModel, Field

from modules.framework.mysql.database import DatabaseConfig
from modules.framework.src.config.base import ConfigBase


class ExerciseServiceSettings(BaseModel):
    """エクササイズサービス設定モデル"""

    description: str = "デモ用のサンプルエクササイズサービス"
    version: str = "1.0.0"
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)

    # サービス固有の設定
    default_duration: int = 30  # 分


class ExerciseServiceConfig(ConfigBase[ExerciseServiceSettings]):
    """エクササイズサービス設定クラス"""

    @classmethod
    def get_default(cls) -> ExerciseServiceSettings:
        """デフォルト設定を取得する"""
        return ExerciseServiceSettings(
            database=DatabaseConfig(
                host="localhost",
                port=3306,
                user="root",
                password="",
                database="exercise_db",
                pool_size=5,
                max_overflow=10,
                pool_timeout=30,
                pool_recycle=1800,
            ),
            default_duration=30,
        )

    @classmethod
    def validate(cls, config: ExerciseServiceSettings) -> tuple[bool, list[str]]:
        """設定値を検証する"""
        errors = []

        if config.default_duration <= 0:
            errors.append("default_duration must be greater than 0")

        return len(errors) == 0, errors

    @classmethod
    def get_model_class(cls) -> type[ExerciseServiceSettings]:
        """設定モデルクラスを取得する"""
        return ExerciseServiceSettings
