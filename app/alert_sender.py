"""분석 요약을 지정한 Outlook 계정으로 Gmail 주소에 발송합니다."""

import logging
from typing import Any, Optional

from app.models import (
    AlertMessage,
    AnalysisResult,
    MailItem,
    OperationResult,
)

LOGGER = logging.getLogger("outlook_ai_assistant")
OUTLOOK_MAIL_ITEM = 0


class AlertSender:
    """원문과 첨부파일을 제외한 업무 요약 알림만 전송합니다."""

    def __init__(
        self,
        enabled: bool,
        sender_account: Optional[str],
        recipient: Optional[str],
        outlook_application: Optional[Any] = None,
    ) -> None:
        self.enabled = enabled
        self.sender_account = sender_account.strip() if sender_account else None
        self.recipient = recipient.strip() if recipient else None
        self._application = outlook_application

    def send_alert(
        self,
        mail_item: MailItem,
        analysis_result: AnalysisResult,
        notion_result: Optional[OperationResult] = None,
    ) -> OperationResult:
        """지정 Outlook 계정을 통해 요약 알림을 보냅니다."""
        if not self.enabled:
            return OperationResult.skip("Gmail 알림: 비활성화")
        if not self.sender_account or not self.recipient:
            return OperationResult(
                success=False,
                message="Gmail 알림: 발신 계정 또는 수신자가 설정되지 않았습니다.",
            )

        pythoncom = None
        initialized_here = False
        try:
            application = self._application
            if application is None:
                import pythoncom as imported_pythoncom
                import win32com.client

                pythoncom = imported_pythoncom
                pythoncom.CoInitialize()
                initialized_here = True
                application = win32com.client.Dispatch("Outlook.Application")

            account = self._find_sender_account(application)
            if account is None:
                return OperationResult(
                    success=False,
                    message="Gmail 알림: 지정한 Outlook 발신 계정을 찾지 못했습니다.",
                )

            alert = self.build_alert_message(
                mail_item, analysis_result, notion_result
            )
            message = application.CreateItem(OUTLOOK_MAIL_ITEM)
            message.To = alert.recipient
            message.Subject = alert.subject
            message.Body = alert.body
            message.SendUsingAccount = account
            message.Send()
            LOGGER.info("Gmail 업무 요약 알림 발송 성공")
            return OperationResult(success=True, message="Gmail 알림: 발송 완료")
        except ImportError:
            return OperationResult(
                success=False,
                message="Gmail 알림: pywin32가 설치되어 있지 않습니다.",
            )
        except Exception as exc:
            LOGGER.error("Gmail 업무 요약 알림 실패: error=%s", type(exc).__name__)
            return OperationResult(
                success=False,
                message="Gmail 알림: 발송 실패 - Outlook 설정을 확인하세요.",
            )
        finally:
            if initialized_here and pythoncom is not None:
                pythoncom.CoUninitialize()

    def build_alert_message(
        self,
        mail_item: MailItem,
        analysis_result: AnalysisResult,
        notion_result: Optional[OperationResult] = None,
    ) -> AlertMessage:
        """메일 원문 없이 분석 결과만 포함한 알림을 만듭니다."""
        notion_status = (
            notion_result.message if notion_result else "Notion 등록: 미실행"
        )
        subject = (
            f"[KCC 업무 알림][{analysis_result.priority}] "
            f"{analysis_result.notion_task_name}"
        )
        body = "\n".join(
            [
                "KCC AI 업무 비서 분석 결과",
                "",
                f"원본 메일 제목: {mail_item.subject}",
                f"업무 요약: {analysis_result.summary}",
                f"우선순위: {analysis_result.priority}",
                f"업무 분류: {analysis_result.category}",
                f"오늘 할 일: {self._join(analysis_result.today_tasks)}",
                f"이번 주 리스크: {self._join(analysis_result.weekly_risks)}",
                f"추천 행동: {self._join(analysis_result.recommended_actions)}",
                f"예상 마감일: {analysis_result.due_date or '미정'}",
                notion_status,
                "",
                "※ 원본 메일 본문과 첨부파일은 포함하지 않았습니다.",
            ]
        )
        return AlertMessage(
            subject=subject[:255],
            body=body,
            recipient=self.recipient or "",
        )

    def _find_sender_account(self, application: Any) -> Optional[Any]:
        session = getattr(application, "Session", None)
        if session is None:
            session = application.GetNamespace("MAPI")
        accounts = session.Accounts
        target = (self.sender_account or "").casefold()

        for index in range(1, accounts.Count + 1):
            account = accounts.Item(index)
            smtp_address = str(getattr(account, "SmtpAddress", "") or "")
            display_name = str(getattr(account, "DisplayName", "") or "")
            if target in {smtp_address.casefold(), display_name.casefold()}:
                return account
        return None

    @staticmethod
    def _join(values: list) -> str:
        return ", ".join(str(value) for value in values) if values else "없음"
