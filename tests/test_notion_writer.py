"""현재 Notion Data Source API를 가짜 객체로 검증합니다."""

import unittest

from app.models import AnalysisResult, MailItem
from app.notion_writer import NotionWriter


class FakePages:
    def __init__(self) -> None:
        self.last_request = None

    def create(self, **kwargs):
        self.last_request = kwargs
        return {"id": "fake-page-id"}


class FakeDataSources:
    def __init__(self, existing_page_id=None) -> None:
        self.existing_page_id = existing_page_id
        self.last_request = None

    def query(self, **kwargs):
        self.last_request = kwargs
        results = (
            [{"id": self.existing_page_id}] if self.existing_page_id else []
        )
        return {"results": results}


class FakeNotionClient:
    def __init__(self, existing_page_id=None) -> None:
        self.pages = FakePages()
        self.data_sources = FakeDataSources(existing_page_id)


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
        notion_task_name="[구매] 부품 납기 확인",
    )


class NotionWriterTests(unittest.TestCase):
    def test_builds_automatic_registration_properties(self) -> None:
        writer = NotionWriter(
            token=None,
            data_source_id="fake-data-source",
            client=FakeNotionClient(),
        )

        properties = writer.build_properties(make_mail(), make_analysis())

        self.assertIn("메일ID", properties)
        self.assertIn("자동등록여부", properties)
        self.assertIn("수신시간", properties)
        self.assertTrue(properties["자동등록여부"]["checkbox"])
        self.assertEqual(properties["우선순위"]["select"]["name"], "보통")

    def test_create_task_uses_data_source_parent(self) -> None:
        client = FakeNotionClient()
        writer = NotionWriter(
            token=None,
            data_source_id="fake-data-source",
            client=client,
        )

        result = writer.create_task(make_mail(), make_analysis())

        self.assertTrue(result.success)
        self.assertEqual(result.reference_id, "fake-page-id")
        self.assertEqual(
            client.pages.last_request["parent"]["data_source_id"],
            "fake-data-source",
        )
        self.assertEqual(
            client.data_sources.last_request["filter"]["property"],
            "메일ID",
        )

    def test_duplicate_mail_is_not_created_again(self) -> None:
        client = FakeNotionClient(existing_page_id="existing-page")
        writer = NotionWriter(
            token=None,
            data_source_id="fake-data-source",
            client=client,
        )

        result = writer.create_task(make_mail(), make_analysis())

        self.assertTrue(result.success)
        self.assertTrue(result.skipped)
        self.assertEqual(result.reference_id, "existing-page")
        self.assertIsNone(client.pages.last_request)

    def test_missing_configuration_returns_safe_failure(self) -> None:
        writer = NotionWriter(token=None, data_source_id=None)
        result = writer.create_task(make_mail(), make_analysis())
        self.assertFalse(result.success)
        self.assertIn("NOTION_DATA_SOURCE_ID", result.message)


if __name__ == "__main__":
    unittest.main()
