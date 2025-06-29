from pydantic import BaseModel

from modules.framework.src.config.base import ConfigBase


class NlpProcesserSettings(BaseModel):
    """記事収集サービスの設定"""

    gemini_api_key: str = ""
    model: str = ""


class NlpProcesserConfig(ConfigBase[NlpProcesserSettings]):
    """記事収集サービスの設定管理クラス"""

    description: str = "記事の要約文と記事の分類をするためのタグを自動で生成するサービス"
    version: str = "1.0.0"

    @classmethod
    def get_default(cls) -> NlpProcesserSettings:
        """デフォルト設定を取得する"""
        # デフォルトの記事ソース
        # ここはデータベースに情報を保存するように変更する可能性があります

        # デフォルト設定を返す
        return NlpProcesserSettings(
            gemini_api_key = "",
            model = "",
        )

    @classmethod
    def validate(cls, config: NlpProcesserSettings) -> tuple[bool, list[str]]:
        """設定値を検証する"""
        errors = []

        return len(errors) == 0, errors

    @classmethod
    def get_model_class(cls) -> type[NlpProcesserSettings]:
        """設定モデルクラスを取得する"""
        return NlpProcesserSettings
