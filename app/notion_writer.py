"""분석한 업무를 중복 없이 Notion 데이터 소스에 자동 등록합니다."""

import logging
from datetime import date, datetime
from typing import Any, Dict, Optional

from app.models import AnalysisResult, MailItem, NotionTask, OperationResult

LOGGER = logging.getLogger("outlook_ai_assistant")
MAX_RICH_TEXT_LENGTH = 2000


class NotionWriter:
    """현재 Notion API의 data_source_id 기반 등록을 감쌉니다."""

    def __init__(
        self,
        token: Optional[str],
        data_source_id: Optional[str],
        client: Optional[Any] = None,
    ) -> None:
        self.token = token
        self.data_source_id = data_source_id
        self._client = client

    def create_task(
        self, mail_item: MailItem, analysis_result: AnalysisResult
    ) -> OperationResult:
        """메일 ID 중복을 확인한 뒤 Notion 페이지를 자동 생성합니다."""
        if not self.data_source_id:
            return OperationResult(
                success=False,
                message="NOTION_DATA_SOURCE_ID가 설정되지 않았습니다.",
            )
        if not self.token and self._client is None:
            return OperationResult(
                success=False,
                message="NOTION_TOKEN이 설정되지 않았습니다.",
            )

        try:
            client = self._get_client()
            existing_page_id = self._find_existing_page(client, mail_item.mail_id)
            if existing_page_id:
                LOGGER.info("Notion 중복 업무 등록 생략")
                return OperationResult(
                    success=True,
                    skipped=True,
                    message="Notion 등록: 이미 등록된 메일입니다.",
                    reference_id=existing_page_id,
                )

            response = client.pages.create(
                parent={"data_source_id": self.data_source_id},
                properties=self.build_properties(mail_item, analysis_result),
            )
            page_id = str(response.get("id", "")).strip()
            LOGGER.info("Notion 업무 자동 등록 성공")
            return OperationResult(
                success=True,
                message="Notion 등록: 완료",
                reference_id=page_id or None,
            )
        except Exception as exc:
            LOGGER.error("Notion 업무 자동 등록 실패: error=%s", type(exc).__name__)
            return OperationResult(
                success=False,
                message=(
                    "Notion 등록: 실패 - Data Source 속성과 연결 설정을 확인하세요."
                ),
            )

    def build_properties(
        self, mail_item: MailItem, analysis_result: AnalysisResult
    ) -> Dict[str, Any]:
        """내부 분석 결과를 정해진 Notion 속성으로 변환합니다."""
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
            "메일ID": self._rich_text(task.mail_id),
            "자동등록여부": {"checkbox": task.auto_registered},
        }
        if task.due_date:
            properties["마감일"] = {"date": {"start": task.due_date}}
        received_at = self._valid_datetime(task.received_at)
        if received_at:
            properties["수신시간"] = {"date": {"start": received_at}}
        return properties

    def _find_existing_page(self, client: Any, mail_id: str) -> Optional[str]:
        """메일ID Rich text 속성으로 기존 페이지를 한 건만 조회합니다."""
        if not mail_id:
            return None
        response = client.data_sources.query(
            data_source_id=self.data_source_id,
            filter={
                "property": "메일ID",
                "rich_text": {"equals": mail_id},
            },
            page_size=1,
        )
        results = response.get("results", [])
        if not results:
            return None
        return str(results[0].get("id", "")).strip() or None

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
            mail_id=mail_item.mail_id,
            received_at=mail_item.received_at,
            auto_registered=True,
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
    def _valid_datetime(value: str) -> Optional[str]:
        if not value:
            return None
        try:
            normalized = value.replace("Z", "+00:00")
            return datetime.fromisoformat(normalized).isoformat()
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
