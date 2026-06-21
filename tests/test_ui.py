"""Tkinter 창 없이 UI Queue 상태 복사를 검증합니다."""

import queue
import unittest

from app.models import (
    AnalysisResult,
    MailItem,
    MailProcessingStatus,
    OperationResult,
)
from app.ui import WorkAssistantUI


class UIQueueTests(unittest.TestCase):
    def test_mail_card_keeps_pending_status_snapshot(self) -> None:
        ui = object.__new__(WorkAssistantUI)
        ui._events = queue.Queue()
        status = MailProcessingStatus(
            mail_id="fake-mail-id",
            notion_result=OperationResult.pending("Notion 등록: 처리 중"),
            alert_result=OperationResult.pending("Gmail 알림: 처리 대기"),
        )
        mail = MailItem(
            mail_id="fake-mail-id",
            subject="Fake",
            sender="sender@example.test",
            received_at="2026-06-21T09:00:00",
            body="Fake",
        )
        analysis = AnalysisResult(
            summary="요약",
            priority="보통",
            category="기타",
        )

        ui.add_mail_card(mail, analysis, status)
        status.notion_result = OperationResult(
            success=True, message="Notion 등록: 완료"
        )

        event_type, payload = ui._events.get_nowait()
        queued_status = payload[2]
        self.assertEqual(event_type, "mail")
        self.assertEqual(
            queued_status.notion_result.message,
            "Notion 등록: 처리 중",
        )


if __name__ == "__main__":
    unittest.main()
