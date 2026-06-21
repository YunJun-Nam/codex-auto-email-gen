"""환경 변수와 프로그램 기본 설정을 안전하게 관리합니다."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

try:
    from dotenv import load_dotenv as _load_dotenv
except ImportError:  # 의존성 설치 전에도 모듈 구조를 확인할 수 있게 합니다.
    _load_dotenv = None


class ConfigurationError(ValueError):
    """사용자가 수정할 수 있는 설정 오류입니다."""


@dataclass
class AppConfig:
    """프로그램 전체에서 공유하는 설정값입니다."""

    use_openai: bool
    openai_api_key: Optional[str]
    openai_model: str
    notion_token: Optional[str]
    notion_database_id: Optional[str]
    attachment_dir: str
    log_dir: str
    watch_interval_sec: int
    max_attachment_size_mb: int
    supported_extensions: Tuple[str, ...]

    def validate(self) -> None:
        """필수 설정 조합을 확인하고 쉬운 오류를 제공합니다."""
        if self.use_openai and not self.openai_api_key:
            raise ConfigurationError(
                "USE_OPENAI=true이지만 OPENAI_API_KEY가 비어 있습니다. "
                ".env 파일을 확인하세요."
            )
        if self.watch_interval_sec < 5:
            raise ConfigurationError("WATCH_INTERVAL_SEC는 5초 이상이어야 합니다.")
        if self.max_attachment_size_mb < 1:
            raise ConfigurationError("MAX_ATTACHMENT_SIZE_MB는 1 이상이어야 합니다.")

    def ensure_directories(self) -> None:
        """로그와 첨부파일 폴더가 없으면 생성합니다."""
        Path(self.attachment_dir).mkdir(parents=True, exist_ok=True)
        Path(self.log_dir).mkdir(parents=True, exist_ok=True)


def _read_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _read_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ConfigurationError(f"{name}은(는) 정수여야 합니다.") from exc


def load_config(env_path: Optional[str] = None, load_env: bool = True) -> AppConfig:
    """로컬 .env와 환경 변수에서 설정을 읽습니다.

    실제 Key와 Token은 반환 객체에만 보관하며 로그로 출력하지 않습니다.
    """
    if load_env:
        dotenv_path = Path(env_path) if env_path else Path(".env")
        if _load_dotenv is not None:
            _load_dotenv(dotenv_path=dotenv_path, override=False)
        elif dotenv_path.exists():
            raise ConfigurationError(
                ".env 파일을 읽으려면 python-dotenv를 설치하세요: "
                "pip install -r requirements.txt"
            )

    config = AppConfig(
        use_openai=_read_bool("USE_OPENAI", default=False),
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5.5").strip() or "gpt-5.5",
        notion_token=os.getenv("NOTION_TOKEN") or None,
        notion_database_id=os.getenv("NOTION_DATABASE_ID") or None,
        attachment_dir=os.getenv("ATTACHMENT_SAVE_DIR", "attachments"),
        log_dir=os.getenv("LOG_DIR", "logs"),
        watch_interval_sec=_read_int("WATCH_INTERVAL_SEC", 15),
        max_attachment_size_mb=_read_int("MAX_ATTACHMENT_SIZE_MB", 20),
        supported_extensions=(
            ".pdf",
            ".xlsx",
            ".xlsm",
            ".pptx",
            ".png",
            ".jpg",
            ".jpeg",
        ),
    )
    config.validate()
    config.ensure_directories()
    return config
