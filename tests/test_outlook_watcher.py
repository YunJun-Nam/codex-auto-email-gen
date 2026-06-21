"""가짜 Outlook 계정과 메시지로 감시 필터를 검증합니다."""

import tempfile
import unittest
from datetime import datetime

from app.outlook_watcher import OutlookWatcher


class Collection:
    def __init__(self, values) -> None:
        self.values = values
        self.Count = len(values)

    def Item(self, index):
        return self.values[index - 1]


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


class FakeStore:
    def __init__(self, inbox) -> None:
        self.inbox = inbox

    def GetDefaultFolder(self, _folder_type):
        return self.inbox


class FakeAccount:
    def __init__(self, smtp_address, inbox) -> None:
        self.SmtpAddress = smtp_address
        self.DisplayName = smtp_address
        self.DeliveryStore = FakeStore(inbox)


class FakeNamespace:
    def __init__(self) -> None:
        self.work_inbox = object()
        self.other_inbox = object()
        self.Accounts = Collection(
            [
                FakeAccount("work@example.test", self.work_inbox),
                FakeAccount("other@example.test", self.other_inbox),
            ]
        )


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

    def test_filters_to_configured_work_account(self) -> None:
        namespace = FakeNamespace()
        with tempfile.TemporaryDirectory() as temp_dir:
            watcher = OutlookWatcher(
                attachment_dir=temp_dir,
                work_email_account="WORK@example.test",
            )
            accounts = watcher.get_watch_accounts(namespace)

        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0][0], "work@example.test")
        self.assertIs(accounts[0][1], namespace.work_inbox)

    def test_returns_all_accounts_without_filter(self) -> None:
        namespace = FakeNamespace()
        with tempfile.TemporaryDirectory() as temp_dir:
            watcher = OutlookWatcher(attachment_dir=temp_dir)
            accounts = watcher.get_watch_accounts(namespace)
        self.assertEqual(len(accounts), 2)

    def test_sanitizes_attachment_filename(self) -> None:
        self.assertEqual(
            OutlookWatcher._safe_filename('report:plan?.pdf'),
            "report_plan_.pdf",
        )


if __name__ == "__main__":
    unittest.main()
