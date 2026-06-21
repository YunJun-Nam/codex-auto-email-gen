"""실제 Notion API 호출 없이 속성 매핑을 검증합니다."""

import unittest

from app.models import AnalysisResult, MailItem
from app.notion_writer import NotionWriter


class FakePages:
    def __init__(self) -> None:
        self.last_request = None

    def create(self, **kwargs):
        self.last_request = kwargs
        return {"id": "fake-page-id"}


class FakeNotionClient:
    def __init__(self) -> None:
        self.pages = FakePages()


def make_mail() -> MailItem:
    return MailItem(
        mail_id="fake-mail-id",
        subject="부품 납기 확인",
        sender="sender@example.test",
        received_at="2026-06-21T09:00:00",
        body="테스트 본문",
    )


def make_analysis() -> AnalysisResult:
    return AnalysisResult(
        summary="납기 확인 요청",
        priority="보통",
        category="구매",
        today_tasks=["납기 확인"],
        weekly_risks=["일정 지연"],
        recommended_actions=["구매 담당자에게 확인"],
        due_date="2026-06-25",
        notion_task_name="부품 납기 확인",
    )


class NotionWriterTests(unittest.TestCase):
    def test_builds_expected_database_properties(self) -> None:
        writer = NotionWriter(
            token=None,
            database_id="fake-database",
            client=FakeNotionClient(),
        )

        properties = writer.build_properties(make_mail(), make_analysis())

        self.assertIn("업무명", properties)
        self.assertIn("마감일", properties)
        self.assertEqual(properties["우선순위"]["select"]["name"], "보통")
        self.assertEqual(properties["업무분류"]["select"]["name"], "구매")

    def test_create_task_returns_success_with_injected_client(self) -> None:
        client = FakeNotionClient()
        writer = NotionWriter(
            token=None,
            database_id="fake-database",
            client=client,
        )

        success, message = writer.create_task(make_mail(), make_analysis())

        self.assertTrue(success)
        self.assertIn("완료", message)
        self.assertEqual(
            client.pages.last_request["parent"]["database_id"],
            "fake-database",
        )

    def test_missing_credentials_returns_safe_failure(self) -> None:
        writer = NotionWriter(token=None, database_id=None)
        success, message = writer.create_task(make_mail(), make_analysis())
        self.assertFalse(success)
        self.assertIn("NOTION_DATABASE_ID", message)


if __name__ == "__main__":
    unittest.main()
