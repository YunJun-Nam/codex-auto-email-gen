"""민감 정보를 남기지 않는 애플리케이션 로그를 설정합니다."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOGGER_NAME = "outlook_ai_assistant"


def setup_logger(log_dir: str, level: int = logging.INFO) -> logging.Logger:
    """콘솔과 회전 파일 로그를 설정합니다.

    메일 본문, 이메일 주소, Key, Token은 호출부에서 로그 메시지에 넣지 않습니다.
    """
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers:
        return logger

    target_dir = Path(log_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    file_handler = RotatingFileHandler(
        target_dir / "assistant.log",
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger
