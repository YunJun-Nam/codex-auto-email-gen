"""가짜 Outlook 메시지로 추출 로직을 검증합니다."""

import tempfile
import unittest
from datetime import datetime

from app.outlook_watcher import OutlookWatcher


class EmptyAttachments:
    Count = 0


class FakeMessage:
    EntryID = "fake-entry-id"
    Subject = "설비 점검 요청"
    SenderEmailAddress = "sender@example.test"
    SenderName = "테스트 발신자"
    ReceivedTime = datetime(2026, 6, 21, 9, 0, 0)
    Body = "실제 회사 자료가 아닌 가짜 테스트 본문입니다."
    Attachments = EmptyAttachments()


class OutlookWatcherTests(unittest.TestCase):
    def test_extracts_common_mail_model(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            watcher = OutlookWatcher(
                attachment_dir=temp_dir,
                supported_extensions=(".pdf",),
            )
            mail = watcher.extract_mail_item(FakeMessage(), "가짜 계정")

        self.assertEqual(mail.mail_id, "fake-entry-id")
        self.assertEqual(mail.subject, "설비 점검 요청")
        self.assertEqual(mail.account_name, "가짜 계정")
        self.assertEqual(mail.attachments, [])

    def test_sanitizes_attachment_filename(self) -> None:
        self.assertEqual(
            OutlookWatcher._safe_filename('report:plan?.pdf'),
            "report_plan_.pdf",
        )


if __name__ == "__main__":
    unittest.main()
