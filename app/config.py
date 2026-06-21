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
    notion_data_source_id: Optional[str]
    work_email_account: Optional[str]
    alert_email_to: Optional[str]
    enable_auto_notion: bool
    enable_email_alert: bool
    attachment_dir: str
    log_dir: str
    watch_interval_sec: int
    max_attachment_size_mb: int
    supported_extensions: Tuple[str, ...]

    def validate(self) -> None:
        """필수 설정 조합을 확인하고 쉬운 오류를 제공합니다."""
        if not self.work_email_account:
            raise ConfigurationError(
                "WORK_EMAIL_ACCOUNT가 비어 있습니다. 감시할 Outlook 업무 계정을 "
                ".env에 입력하세요."
            )
        if self.use_openai and not self.openai_api_key:
            raise ConfigurationError(
                "USE_OPENAI=true이지만 OPENAI_API_KEY가 비어 있습니다. "
                ".env 파일을 확인하세요."
            )
        if self.enable_auto_notion:
            if not self.notion_token:
                raise ConfigurationError(
                    "ENABLE_AUTO_NOTION=true이지만 NOTION_TOKEN이 비어 있습니다."
                )
            if not self.notion_data_source_id:
                raise ConfigurationError(
                    "ENABLE_AUTO_NOTION=true이지만 NOTION_DATA_SOURCE_ID가 "
                    "비어 있습니다."
                )
        if self.enable_email_alert:
            if not self.work_email_account:
                raise ConfigurationError(
                    "ENABLE_EMAIL_ALERT=true이지만 WORK_EMAIL_ACCOUNT가 "
                    "비어 있습니다."
                )
            if not self.alert_email_to:
                raise ConfigurationError(
                    "ENABLE_EMAIL_ALERT=true이지만 ALERT_EMAIL_TO가 비어 있습니다."
                )
            if "@" not in self.alert_email_to:
                raise ConfigurationError(
                    "ALERT_EMAIL_TO에 올바른 이메일 주소를 입력하세요."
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


def _read_optional(name: str) -> Optional[str]:
    value = os.getenv(name)
    return value.strip() if value and value.strip() else None


def load_config(env_path: Optional[str] = None, load_env: bool = True) -> AppConfig:
    """로컬 .env와 환경 변수에서 설정을 읽습니다.

    실제 Key, Token, 이메일 주소는 반환 객체에만 보관하며 로그로 출력하지 않습니다.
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

    # 최신 Notion API는 data_source_id를 사용합니다. 기존 사용자를 위해
    # NOTION_DATABASE_ID도 fallback으로 읽되 새 설정은 DATA_SOURCE_ID를 권장합니다.
    notion_data_source_id = _read_optional("NOTION_DATA_SOURCE_ID")
    if notion_data_source_id is None:
        notion_data_source_id = _read_optional("NOTION_DATABASE_ID")

    config = AppConfig(
        use_openai=_read_bool("USE_OPENAI", default=False),
        openai_api_key=_read_optional("OPENAI_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5.5").strip() or "gpt-5.5",
        notion_token=_read_optional("NOTION_TOKEN"),
        notion_data_source_id=notion_data_source_id,
        work_email_account=_read_optional("WORK_EMAIL_ACCOUNT"),
        alert_email_to=_read_optional("ALERT_EMAIL_TO"),
        enable_auto_notion=_read_bool("ENABLE_AUTO_NOTION", default=False),
        enable_email_alert=_read_bool("ENABLE_EMAIL_ALERT", default=False),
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
