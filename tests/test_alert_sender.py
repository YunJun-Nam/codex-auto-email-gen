"""실제 메일을 보내지 않고 Outlook Gmail 알림을 검증합니다."""

import unittest

from app.alert_sender import AlertSender
from app.models import AnalysisResult, MailItem, OperationResult


class Collection:
    def __init__(self, values) -> None:
        self.values = values
        self.Count = len(values)

    def Item(self, index):
        return self.values[index - 1]


class FakeAccount:
    def __init__(self, smtp_address) -> None:
        self.SmtpAddress = smtp_address
        self.DisplayName = smtp_address


class FakeSession:
    def __init__(self, accounts) -> None:
        self.Accounts = Collection(accounts)


class FakeOutgoingMessage:
    def __init__(self) -> None:
        self.To = ""
        self.Subject = ""
        self.Body = ""
        self.SendUsingAccount = None
        self.sent = False

    def Send(self) -> None:
        self.sent = True


class FakeOutlookApplication:
    def __init__(self, accounts) -> None:
        self.Session = FakeSession(accounts)
        self.message = FakeOutgoingMessage()

    def CreateItem(self, _item_type):
        return self.message


def make_mail() -> MailItem:
    return MailItem(
        mail_id="fake-mail-id",
        subject="설비 알람 확인",
        sender="sender@example.test",
        received_at="2026-06-21T09:00:00",
        body="THIS ORIGINAL BODY MUST NOT BE SENT",
    )


def make_analysis() -> AnalysisResult:
    return AnalysisResult(
        summary="설비 알람 점검 요청",
        priority="높음",
        category="설비",
        today_tasks=["현장 설비 상태 확인"],
        weekly_risks=["생산 차질 위험"],
        recommended_actions=["설비 담당자 공유"],
        due_date=None,
        notion_task_name="[설비] 알람 원인 확인",
    )


class AlertSenderTests(unittest.TestCase):
    def test_sends_summary_with_matching_outlook_account(self) -> None:
        account = FakeAccount("work@example.test")
        application = FakeOutlookApplication([account])
        sender = AlertSender(
            enabled=True,
            sender_account="WORK@example.test",
            recipient="alert@example.test",
            outlook_application=application,
        )

        result = sender.send_alert(
            make_mail(),
            make_analysis(),
            OperationResult(success=True, message="Notion 등록: 완료"),
        )

        self.assertTrue(result.success)
        self.assertTrue(application.message.sent)
        self.assertIs(application.message.SendUsingAccount, account)
        self.assertEqual(application.message.To, "alert@example.test")
        self.assertIn("설비 알람 점검 요청", application.message.Body)
        self.assertNotIn("THIS ORIGINAL BODY MUST NOT BE SENT", application.message.Body)

    def test_does_not_fall_back_to_default_sender(self) -> None:
        application = FakeOutlookApplication([FakeAccount("other@example.test")])
        sender = AlertSender(
            enabled=True,
            sender_account="work@example.test",
            recipient="alert@example.test",
            outlook_application=application,
        )

        result = sender.send_alert(make_mail(), make_analysis())

        self.assertFalse(result.success)
        self.assertFalse(application.message.sent)
        self.assertIn("발신 계정", result.message)

    def test_disabled_alert_is_skipped(self) -> None:
        sender = AlertSender(
            enabled=False,
            sender_account=None,
            recipient=None,
        )
        result = sender.send_alert(make_mail(), make_analysis())
        self.assertTrue(result.skipped)


if __name__ == "__main__":
    unittest.main()
