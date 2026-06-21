"""사용자가 승인한 업무를 Notion 데이터베이스에 등록합니다."""

import logging
from datetime import date
from typing import Any, Dict, Optional, Tuple

from app.models import AnalysisResult, MailItem, NotionTask

LOGGER = logging.getLogger("outlook_ai_assistant")
MAX_RICH_TEXT_LENGTH = 2000


class NotionWriter:
    """Notion API 의존성을 주입 가능한 형태로 감쌉니다."""

    def __init__(
        self,
        token: Optional[str],
        database_id: Optional[str],
        client: Optional[Any] = None,
    ) -> None:
        self.token = token
        self.database_id = database_id
        self._client = client

    def create_task(
        self, mail_item: MailItem, analysis_result: AnalysisResult
    ) -> Tuple[bool, str]:
        """Notion 페이지를 만들고 성공 여부와 사용자 메시지를 반환합니다."""
        if not self.database_id:
            return False, "NOTION_DATABASE_ID가 설정되지 않았습니다."
        if not self.token and self._client is None:
            return False, "NOTION_TOKEN이 설정되지 않았습니다."

        try:
            client = self._get_client()
            response = client.pages.create(
                parent={"database_id": self.database_id},
                properties=self.build_properties(mail_item, analysis_result),
            )
            page_id = str(response.get("id", "")).strip()
            LOGGER.info("Notion 업무 등록 성공")
            return True, f"Notion 등록 완료 ({page_id or '페이지 생성됨'})"
        except Exception as exc:
            LOGGER.error("Notion 업무 등록 실패: error=%s", type(exc).__name__)
            return (
                False,
                "Notion 등록에 실패했습니다. DB 속성명과 연결 설정을 확인하세요.",
            )

    def build_properties(
        self, mail_item: MailItem, analysis_result: AnalysisResult
    ) -> Dict[str, Any]:
        """내부 분석 결과를 정해진 Notion DB 속성으로 변환합니다."""
        task = self._build_task(mail_item, analysis_result)
        properties: Dict[str, Any] = {
            "업무명": {
                "title": [{"text": {"content": self._limit(task.task_name)}}]
            },
            "상태": {"select": {"name": task.status}},
            "우선순위": {"select": {"name": task.priority}},
            "업무분류": {"select": {"name": task.category}},
            "메일요약": self._rich_text(task.mail_summary),
            "추천행동": self._rich_text(task.recommended_action),
            "원본메일제목": self._rich_text(task.original_subject),
            "발신자": self._rich_text(task.sender),
        }
        if task.due_date:
            properties["마감일"] = {"date": {"start": task.due_date}}
        return properties

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            from notion_client import Client
        except ImportError as exc:
            raise RuntimeError("notion-client가 설치되어 있지 않습니다.") from exc
        self._client = Client(auth=self.token)
        return self._client

    @staticmethod
    def _build_task(
        mail_item: MailItem, analysis_result: AnalysisResult
    ) -> NotionTask:
        due_date = NotionWriter._valid_date(analysis_result.due_date)
        actions = "\n".join(analysis_result.recommended_actions)
        return NotionTask(
            task_name=(
                analysis_result.notion_task_name.strip()
                or mail_item.subject.strip()
                or "메일 업무"
            ),
            mail_summary=analysis_result.summary,
            recommended_action=actions,
            priority=analysis_result.priority,
            category=analysis_result.category,
            status="대기",
            due_date=due_date,
            original_subject=mail_item.subject,
            sender=mail_item.sender,
        )

    @staticmethod
    def _valid_date(value: Optional[str]) -> Optional[str]:
        if not value:
            return None
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            return None

    @staticmethod
    def _limit(value: str) -> str:
        return value[:MAX_RICH_TEXT_LENGTH]

    @classmethod
    def _rich_text(cls, value: str) -> Dict[str, Any]:
        return {
            "rich_text": [{"text": {"content": cls._limit(value)}}]
            if value
            else []
        }
