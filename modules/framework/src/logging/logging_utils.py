import logging
import re
import sys
from typing import Any, ClassVar

import yaml

# ANSI カラーコード
RESET = "\033[0m"
BLACK = "\033[30m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"
BRIGHT_BLACK = "\033[90m"
BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_BLUE = "\033[94m"
BRIGHT_MAGENTA = "\033[95m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

# 背景色
BG_RED = "\033[41m"


class ColorFormatter(logging.Formatter):
    """ログレベルに応じた色付けを行うフォーマッタ"""

    COLORS: ClassVar[dict[str, str]] = {
        "DEBUG": BRIGHT_CYAN,
        "INFO": BRIGHT_GREEN,
        "WARNING": BRIGHT_YELLOW,
        "ERROR": BRIGHT_RED,
        "CRITICAL": BG_RED + BRIGHT_WHITE,
    }

    MODULE_COLORS: ClassVar[dict[str, str]] = {
        "modules.framework": BRIGHT_BLUE,
        "src.services": BRIGHT_MAGENTA,
        "uvicorn": BRIGHT_CYAN,
        "fastapi": BRIGHT_CYAN,
    }

    # ANSIカラーコード
    STAUS_CODE_COLORS: ClassVar[dict[str, str]] = {
        "red": "\x1b[31m",
        "bold_red": "\x1b[31;1m",
        "green": "\x1b[32m",
        "yellow": "\x1b[33m",
        "reset": "\x1b[0m",
    }

    # ステータスコードにマッチする正規表現
    STATUS_CODE_PATTERN = re.compile(r'"[^"]*"\s(\d{3})')

    def __init__(self, fmt: str | None = None, datefmt: str | None = None, style: str | None = "%") -> None:
        super().__init__(fmt, datefmt, style)

    def format(self, record: logging.LogRecord) -> str:
        """ログレコードを色付きフォーマットで出力"""
        # タイムスタンプの部分
        log_fmt = "%(asctime)s - "

        # モジュール名の色分け
        module_color = None
        for prefix, color in self.MODULE_COLORS.items():
            if record.name.startswith(prefix):
                module_color = color
                break

        # ログレベルの色設定
        level_color = self.COLORS.get(record.levelname, "")
        if level_color:
            log_fmt += f"{level_color}%(levelname)s{RESET} - "
        else:
            log_fmt += "%(levelname)s - "

        if module_color:
            log_fmt += f"{module_color}%(name)s{RESET} - "
        else:
            log_fmt += "%(name)s - "
        log_fmt += "%(message)s"


        # 新しいフォーマッタを作成して使用
        formatter = logging.Formatter(log_fmt, self.datefmt)
        return formatter.format(record)


def setup_logging(
    log_level: str = "info",
    enable_colors: bool = True,
    log_file: str | None = None,
) -> None:
    """
    ログの設定を行う

    Parameters
    ----------
    log_level : str
        ログレベル ("debug", "info", "warning", "error", "critical")
    enable_colors : bool
        カラー出力を有効にするかどうか
    log_file : Optional[str]
        ログファイルのパス (Noneの場合は標準出力のみ)

    """
    # ログレベルの設定
    level = getattr(logging, log_level.upper(), logging.INFO)

    # ルートロガーの設定
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # 既存のハンドラを削除
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # 標準出力へのハンドラ
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)

    # フォーマッタの設定
    formatter = ColorFormatter(datefmt="%Y-%m-%d %H:%M:%S") if enable_colors else logging.Formatter("%(asctime)s - %(levelname)s - %(name)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # ファイル出力の設定
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s - %(levelname)s - %(message)s - %(name)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            ),
        )
        root_logger.addHandler(file_handler)


def get_uvicorn_log_config(log_level: str = "info", enable_colors: bool = True) -> dict[str, Any]:
    """
    Uvicornで使用するシンプルなログ設定を取得

    Parameters
    ----------
    log_level : str
        ログレベル
    enable_colors : bool
        カラー出力を有効にするかどうか

    Returns
    -------
    Dict[str, Any]
        ログ設定辞書

    """
    # シンプルな設定を作成
    formatter_class = "modules.framework.src.logging.logging_utils.ColorFormatter" if enable_colors else None
    formatter_fmt = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    formatter_datefmt = "%Y-%m-%d %H:%M:%S"

    log_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "()": formatter_class,
                "format": formatter_fmt,
                "datefmt": formatter_datefmt,
            },
        },
        "handlers": {
            "default": {
                "formatter": "default",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stderr",
            },
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "default",
            },
        },
        "loggers": {
            "uvicorn": {
                "handlers": ["default"],
                "level": log_level.upper(),
            },
            "uvicorn.error": {
                "handlers": ["console"],
                "level": log_level.upper(),
                "propagate": False,
            },
            "uvicorn.access": {
                "handlers": ["default"],
                "level": log_level.upper(),
                "propagate": False,
            },
        },
    }

    return log_config.copy()


def get_uvicorn_config_yaml(log_level: str = "info") -> str:
    """
    UvicornのYAML形式のログ設定を取得

    Parameters
    ----------
    log_level : str
        ログレベル

    Returns
    -------
    str
        YAML形式のログ設定

    """
    config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "default",
            },
        },
        "loggers": {
            "uvicorn": {
                "handlers": ["console"],
                "level": log_level.upper(),
            },
        },
    }

    return yaml.dump(config)
