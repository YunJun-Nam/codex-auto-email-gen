"""모듈 사이에서 공통으로 사용하는 데이터 형식을 정의합니다."""

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Mapping, Optional


def _to_string_list(value: Any) -> List[str]:
    """AI 응답의 값을 안전한 문자열 목록으로 바꿉니다."""
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    return [text] if text else []


@dataclass
class AttachmentInfo:
    """Outlook 첨부파일의 기본 정보와 분석 상태입니다."""

    file_name: str
    file_path: str = ""
    size_bytes: int = 0
    file_type: str = ""
    summary: str = ""
    error: Optional[str] = None


@dataclass
class MailItem:
    """Outlook에서 추출한 메일을 모듈 공통 형식으로 표현합니다."""

    mail_id: str
    subject: str
    sender: str
    received_at: str
    body: str
    account_name: str = ""
    attachments: List[AttachmentInfo] = field(default_factory=list)
    processing_status: str = "new"


@dataclass
class AnalysisResult:
    """규칙 기반 분석기와 OpenAI 분석기가 공통으로 반환하는 결과입니다."""

    summary: str
    priority: str
    category: str
    today_tasks: List[str] = field(default_factory=list)
    weekly_risks: List[str] = field(default_factory=list)
    recommended_actions: List[str] = field(default_factory=list)
    due_date: Optional[str] = None
    notion_task_name: str = ""

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "AnalysisResult":
        """JSON 객체를 검증 가능한 AnalysisResult로 변환합니다."""
        summary = str(data.get("summary", "")).strip()
        priority = str(data.get("priority", "")).strip()
        category = str(data.get("category", "")).strip()

        if not summary or not priority or not category:
            raise ValueError("분석 결과에 summary, priority, category가 필요합니다.")

        due_date_value = data.get("due_date")
        due_date = str(due_date_value).strip() if due_date_value else None
        task_name = str(data.get("notion_task_name", "")).strip()

        return cls(
            summary=summary,
            priority=priority,
            category=category,
            today_tasks=_to_string_list(data.get("today_tasks")),
            weekly_risks=_to_string_list(data.get("weekly_risks")),
            recommended_actions=_to_string_list(data.get("recommended_actions")),
            due_date=due_date,
            notion_task_name=task_name,
        )

    def to_dict(self) -> Dict[str, Any]:
        """JSON 저장이나 테스트에 사용할 사전 형태로 변환합니다."""
        return asdict(self)


@dataclass
class NotionTask:
    """Notion 업무 DB에 등록하기 직전의 내부 데이터입니다."""

    task_name: str
    mail_summary: str
    recommended_action: str
    priority: str
    category: str
    status: str
    due_date: Optional[str]
    original_subject: str
    sender: str
    mail_id: str
    received_at: str
    auto_registered: bool = True


@dataclass
class AlertMessage:
    """Outlook을 통해 Gmail로 보낼 최소한의 알림 내용입니다."""

    subject: str
    body: str
    recipient: str


@dataclass
class OperationResult:
    """Notion 등록과 이메일 발송의 공통 처리 결과입니다."""

    success: bool
    message: str
    reference_id: Optional[str] = None
    skipped: bool = False

    @classmethod
    def pending(cls, message: str) -> "OperationResult":
        return cls(success=False, message=message)

    @classmethod
    def skip(cls, message: str) -> "OperationResult":
        return cls(success=False, message=message, skipped=True)


@dataclass
class MailProcessingStatus:
    """한 메일의 자동 Notion 등록과 Gmail 알림 처리 상태입니다."""

    mail_id: str
    notion_result: OperationResult
    alert_result: OperationResult
