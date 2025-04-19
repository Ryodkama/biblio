import io
import logging
import sys

from fastapi import FastAPI

# オリジナルの標準出力とエラー出力を保存
original_stdout = sys.stdout
original_stderr = sys.stderr


class LoggingStream(io.TextIOBase):
    """ログにリダイレクトするためのストリーム"""

    def __init__(self, logger: logging.Logger, level: int = logging.INFO) -> None:
        self.logger = logger
        self.level = level
        self.buffer = ""

    def write(self, message: str) -> int:
        """テキストを書き込み、改行でログ出力する"""
        if message.strip():
            # 改行を含む場合は行ごとに処理
            if "\n" in message:
                lines = message.split("\n")
                for line in lines:
                    if line.strip():
                        self._process_line(line)
            else:
                self._process_line(message)

        return len(message)

    def _process_line(self, line: str) -> None:
        """1行を処理してログ出力する"""
        # INFOで始まる行は特別処理
        if line.lstrip().startswith("INFO:"):
            clean_line = line.lstrip()[5:].strip()
            self.logger.log(self.level, clean_line)
        # 空白行は無視
        elif line.strip():
            self.logger.log(self.level, line.rstrip())

    def flush(self) -> None:
        """バッファをフラッシュする"""


def setup_stream_redirect() -> None:
    """標準出力と標準エラー出力をロガーにリダイレクトする"""
    # Uvicorn用のロガーを取得
    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_logger.setLevel(logging.INFO)

    # 標準出力をロギングストリームにリダイレクト
    sys.stdout = LoggingStream(uvicorn_logger, logging.INFO)

    # 標準エラー出力もリダイレクト
    sys.stderr = LoggingStream(uvicorn_logger, logging.ERROR)


def restore_streams() -> None:
    """標準出力と標準エラー出力を元に戻す"""
    sys.stdout = original_stdout
    sys.stderr = original_stderr


def patch_uvicorn_logger() -> None:
    """Uvicornのロガーをパッチする"""
    import uvicorn.config

    def patched_configure_logging() -> None:
        """パッチされたログ設定関数"""
        # オリジナルの処理を実行しない
        # すでに設定されたロガーを使用するように

    # 関数を置き換え
    uvicorn.config.Config.configure_logging = patched_configure_logging


# Uvicornのロガーパッチを適用
patch_uvicorn_logger()


# Uvicornサーバー起動前に呼び出す関数
def prepare_uvicorn_logging() -> None:
    """Uvicornが起動する前にロギング設定を準備する"""
    setup_stream_redirect()


# テスト用のシンプルなUvicornランナー
def run_uvicorn_with_logging(app: FastAPI, host: str = "127.0.0.1", port: int = 8000) -> None:
    """カスタムロギングでUvicornを実行する"""
    import uvicorn

    # ロギングリダイレクト設定
    prepare_uvicorn_logging()

    try:
        # Uvicorn実行
        uvicorn.run(app, host=host, port=port, log_config=None)
    finally:
        # ストリームを元に戻す
        restore_streams()
