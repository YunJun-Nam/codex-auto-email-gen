"""가짜 모듈로 자동 처리 순서를 검증합니다."""

import logging
import unittest
from types import SimpleNamespace

from app.main import WorkAssistantApp
from app.models import AnalysisResult, MailItem, OperationResult


class FakeAnalyzer:
    def __init__(self, events):
        self.events = events

    def analyze(self, _mail, _attachment_summary):
        self.events.append("analyze")
        return AnalysisResult(
            summary="업무 요약",
            priority="보통",
            category="기타",
            today_tasks=["요청 확인"],
            weekly_risks=["일정 지연"],
            recommended_actions=["담당자 지정"],
            notion_task_name="[기타] 요청 확인",
        )


class FakeNotionWriter:
    def __init__(self, events):
        self.events = events

    def create_task(self, _mail, _analysis):
        self.events.append("notion")
        return OperationResult(success=True, message="Notion 등록: 완료")


class FakeDuplicateNotionWriter(FakeNotionWriter):
    def create_task(self, _mail, _analysis):
        self.events.append("notion")
        return OperationResult(
            success=True,
            skipped=True,
            message="Notion 등록: 이미 등록된 메일입니다.",
        )


class FakeAlertSender:
    def __init__(self, events):
        self.events = events

    def send_alert(self, _mail, _analysis, notion_result):
        self.events.append("alert")
        if not notion_result.success:
            raise AssertionError("Notion 결과가 Gmail 알림보다 먼저 필요합니다.")
        return OperationResult(success=True, message="Gmail 알림: 발송 완료")


class FakeUI:
    def __init__(self, events):
        self.events = events
        self.status_messages = []

    def set_status(self, message):
        self.status_messages.append(message)

    def add_mail_card(self, _mail, _analysis, status):
        self.events.append("ui_add")
        self.assert_pending = status.notion_result.message

    def update_processing_status(self, _status):
        self.events.append("ui_update")


class MainFlowTests(unittest.TestCase):
    def test_processes_in_requested_automatic_order(self) -> None:
        events = []
        app = object.__new__(WorkAssistantApp)
        app.config = SimpleNamespace(
            enable_auto_notion=True,
            enable_email_alert=True,
            max_attachment_size_mb=20,
        )
        app.logger = logging.getLogger("test-main")
        app.analyzer = FakeAnalyzer(events)
        app.notion_writer = FakeNotionWriter(events)
        app.alert_sender = FakeAlertSender(events)
        app.ui = FakeUI(events)
        mail = MailItem(
            mail_id="fake-mail-id",
            subject="Test request",
            sender="sender@example.test",
            received_at="2026-06-21T09:00:00",
            body="Fake body",
        )

        app._process_mail(mail)

        self.assertEqual(
            events,
            [
                "analyze",
                "ui_add",
                "notion",
                "ui_update",
                "alert",
                "ui_update",
            ],
        )
        self.assertEqual(mail.processing_status, "completed")
        self.assertEqual(app.ui.assert_pending, "Notion 등록: 처리 중")

    def test_duplicate_notion_mail_does_not_send_duplicate_alert(self) -> None:
        events = []
        app = object.__new__(WorkAssistantApp)
        app.config = SimpleNamespace(
            enable_auto_notion=True,
            enable_email_alert=True,
            max_attachment_size_mb=20,
        )
        app.logger = logging.getLogger("test-main-duplicate")
        app.analyzer = FakeAnalyzer(events)
        app.notion_writer = FakeDuplicateNotionWriter(events)
        app.alert_sender = FakeAlertSender(events)
        app.ui = FakeUI(events)
        mail = MailItem(
            mail_id="duplicate-mail-id",
            subject="Duplicate request",
            sender="sender@example.test",
            received_at="2026-06-21T09:00:00",
            body="Fake body",
        )

        app._process_mail(mail)

        self.assertNotIn("alert", events)
        self.assertEqual(mail.processing_status, "completed")


if __name__ == "__main__":
    unittest.main()
