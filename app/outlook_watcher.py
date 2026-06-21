"""Windows Desktop Outlook의 모든 계정을 폴링 방식으로 감시합니다."""

import logging
import re
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, List, Optional, Sequence, Set, Tuple
from uuid import uuid4

from app.models import AttachmentInfo, MailItem

LOGGER = logging.getLogger("outlook_ai_assistant")
MAIL_ITEM_CLASS = 43
OUTLOOK_INBOX_FOLDER = 6


class OutlookWatcher:
    """Outlook 신규 메일을 일정 간격으로 확인합니다.

    COM 연결은 감시 스레드 안에서 만들며, 메일을 삭제·이동·수정하지 않습니다.
    """

    def __init__(
        self,
        attachment_dir: str,
        work_email_account: Optional[str] = None,
        watch_interval_sec: int = 15,
        supported_extensions: Sequence[str] = (),
        max_attachment_size_mb: int = 20,
        lookback_minutes: int = 10,
        max_items_per_account: int = 50,
    ) -> None:
        self.attachment_dir = Path(attachment_dir)
        self.work_email_account = (
            work_email_account.strip().casefold() if work_email_account else None
        )
        self.watch_interval_sec = watch_interval_sec
        self.supported_extensions = {
            extension.lower() for extension in supported_extensions
        }
        self.max_attachment_size_bytes = max_attachment_size_mb * 1024 * 1024
        self.lookback_minutes = lookback_minutes
        self.max_items_per_account = max_items_per_account
        self._processed_ids: Set[str] = set()
        self._processed_lock = threading.Lock()
        self._stop_event = threading.Event()

    def get_accounts(self, namespace: Optional[Any] = None) -> List[Tuple[str, Any]]:
        """Outlook에 등록된 모든 계정의 SMTP 주소와 Inbox를 반환합니다."""
        outlook_namespace = namespace or self._connect()
        accounts: List[Tuple[str, Any]] = []

        outlook_accounts = getattr(outlook_namespace, "Accounts", None)
        if outlook_accounts is not None:
            for index in range(1, outlook_accounts.Count + 1):
                account = outlook_accounts.Item(index)
                try:
                    store = account.DeliveryStore
                    inbox = store.GetDefaultFolder(OUTLOOK_INBOX_FOLDER)
                    smtp_address = str(getattr(account, "SmtpAddress", "") or "")
                    display_name = str(
                        getattr(account, "DisplayName", f"계정 {index}")
                    )
                    account_name = smtp_address or display_name
                    accounts.append((account_name, inbox))
                except Exception as exc:
                    LOGGER.warning(
                        "Outlook 계정 Inbox 접근 실패: account_index=%s error=%s",
                        index,
                        type(exc).__name__,
                    )

        # 일부 Outlook 환경은 Accounts 대신 Stores에서만 Inbox를 제공합니다.
        if not accounts:
            stores = outlook_namespace.Stores
            for index in range(1, stores.Count + 1):
                store = stores.Item(index)
                try:
                    inbox = store.GetDefaultFolder(OUTLOOK_INBOX_FOLDER)
                    display_name = str(
                        getattr(store, "DisplayName", f"계정 {index}")
                    )
                    accounts.append((display_name, inbox))
                except Exception as exc:
                    LOGGER.warning(
                        "Outlook Store Inbox 접근 실패: store_index=%s error=%s",
                        index,
                        type(exc).__name__,
                    )
        return accounts

    def get_watch_accounts(
        self, namespace: Optional[Any] = None
    ) -> List[Tuple[str, Any]]:
        """설정된 업무 계정과 일치하는 Inbox만 감시 대상으로 반환합니다."""
        accounts = self.get_accounts(namespace)
        if not self.work_email_account:
            return accounts

        matched = [
            account
            for account in accounts
            if account[0].strip().casefold() == self.work_email_account
        ]
        if not matched:
            LOGGER.warning("지정한 WORK_EMAIL_ACCOUNT를 Outlook에서 찾지 못했습니다.")
        return matched

    def fetch_recent_mails(self, namespace: Optional[Any] = None) -> List[MailItem]:
        """모든 계정에서 최근에 도착했고 아직 처리하지 않은 메일을 찾습니다."""
        outlook_namespace = namespace or self._connect()
        new_mails: List[MailItem] = []

        for account_name, inbox in self.get_watch_accounts(outlook_namespace):
            try:
                items = inbox.Items
                items.Sort("[ReceivedTime]", True)
                item_count = min(int(items.Count), self.max_items_per_account)

                for index in range(1, item_count + 1):
                    message = items.Item(index)
                    if getattr(message, "Class", MAIL_ITEM_CLASS) != MAIL_ITEM_CLASS:
                        continue
                    if not self._is_recent(getattr(message, "ReceivedTime", None)):
                        continue

                    mail_id = str(getattr(message, "EntryID", "")).strip()
                    if not mail_id or self._is_processed(mail_id):
                        continue

                    mail_item = self.extract_mail_item(message, account_name)
                    self._mark_processed(mail_id)
                    new_mails.append(mail_item)
            except Exception as exc:
                LOGGER.error(
                    "Outlook 계정 메일 조회 실패: error=%s", type(exc).__name__
                )

        return new_mails

    def extract_mail_item(
        self, outlook_message: Any, account_name: str = ""
    ) -> MailItem:
        """Outlook COM 메시지를 모듈 공통 MailItem으로 변환합니다."""
        mail_id = str(getattr(outlook_message, "EntryID", "")).strip()
        subject = str(getattr(outlook_message, "Subject", "") or "(제목 없음)")
        sender = self._extract_sender(outlook_message)
        received_time = getattr(outlook_message, "ReceivedTime", None)
        received_at = self._to_iso_string(received_time)
        body = str(getattr(outlook_message, "Body", "") or "")
        attachments = self.save_attachments(outlook_message)

        return MailItem(
            mail_id=mail_id,
            subject=subject,
            sender=sender,
            received_at=received_at,
            body=body,
            account_name=account_name,
            attachments=attachments,
        )

    def save_attachments(self, outlook_message: Any) -> List[AttachmentInfo]:
        """지원 첨부파일을 임시 폴더에 저장하고 메타데이터를 반환합니다."""
        attachment_infos: List[AttachmentInfo] = []
        attachments = getattr(outlook_message, "Attachments", None)
        if attachments is None:
            return attachment_infos

        self.attachment_dir.mkdir(parents=True, exist_ok=True)
        for index in range(1, int(attachments.Count) + 1):
            attachment = attachments.Item(index)
            raw_name = str(getattr(attachment, "FileName", f"attachment_{index}"))
            safe_name = self._safe_filename(raw_name)
            suffix = Path(safe_name).suffix.lower()
            size_bytes = int(getattr(attachment, "Size", 0) or 0)
            info = AttachmentInfo(
                file_name=safe_name,
                size_bytes=size_bytes,
                file_type=suffix,
            )

            if suffix not in self.supported_extensions:
                info.error = "지원하지 않는 첨부파일 형식입니다."
                attachment_infos.append(info)
                continue
            if size_bytes > self.max_attachment_size_bytes:
                info.error = "허용된 첨부파일 크기를 초과했습니다."
                attachment_infos.append(info)
                continue

            target = self.attachment_dir / f"{uuid4().hex[:8]}_{safe_name}"
            try:
                attachment.SaveAsFile(str(target.resolve()))
                info.file_path = str(target)
            except Exception as exc:
                info.error = "첨부파일 저장에 실패했습니다."
                LOGGER.warning(
                    "Outlook 첨부파일 저장 실패: file=%s error=%s",
                    safe_name,
                    type(exc).__name__,
                )
            attachment_infos.append(info)

        return attachment_infos

    def start_watch(self, callback: Callable[[MailItem], None]) -> None:
        """중단 요청 전까지 Outlook을 폴링하고 신규 메일을 callback으로 전달합니다."""
        self._stop_event.clear()
        pythoncom = None
        try:
            import pythoncom as imported_pythoncom

            pythoncom = imported_pythoncom
            pythoncom.CoInitialize()
            namespace = self._connect()
            LOGGER.info("Outlook 메일 감시 시작")

            while not self._stop_event.is_set():
                try:
                    for mail_item in self.fetch_recent_mails(namespace):
                        try:
                            callback(mail_item)
                        except Exception as exc:
                            LOGGER.error(
                                "신규 메일 처리 callback 실패: error=%s",
                                type(exc).__name__,
                            )
                except Exception as exc:
                    LOGGER.error(
                        "Outlook 감시 반복 실패: error=%s", type(exc).__name__
                    )
                self._stop_event.wait(self.watch_interval_sec)
        except ImportError:
            LOGGER.error("pywin32가 설치되어 있지 않아 Outlook을 연결할 수 없습니다.")
        except Exception as exc:
            LOGGER.error("Outlook 연결 실패: error=%s", type(exc).__name__)
        finally:
            if pythoncom is not None:
                pythoncom.CoUninitialize()
            LOGGER.info("Outlook 메일 감시 종료")

    def stop(self) -> None:
        """감시 루프가 다음 대기 시점에 안전하게 종료되도록 요청합니다."""
        self._stop_event.set()

    @staticmethod
    def _connect() -> Any:
        try:
            import win32com.client
        except ImportError as exc:
            raise RuntimeError("pywin32가 설치되어 있지 않습니다.") from exc
        application = win32com.client.Dispatch("Outlook.Application")
        return application.GetNamespace("MAPI")

    def _is_processed(self, mail_id: str) -> bool:
        with self._processed_lock:
            return mail_id in self._processed_ids

    def _mark_processed(self, mail_id: str) -> None:
        with self._processed_lock:
            self._processed_ids.add(mail_id)

    def _is_recent(self, received_time: Any) -> bool:
        if received_time is None:
            return False
        try:
            timezone = getattr(received_time, "tzinfo", None)
            now = datetime.now(timezone) if timezone else datetime.now()
            return received_time >= now - timedelta(minutes=self.lookback_minutes)
        except (TypeError, ValueError):
            return True

    @staticmethod
    def _extract_sender(message: Any) -> str:
        sender_email = str(getattr(message, "SenderEmailAddress", "") or "")
        if sender_email and not sender_email.startswith("/"):
            return sender_email
        try:
            exchange_user = message.Sender.GetExchangeUser()
            smtp_address = str(exchange_user.PrimarySmtpAddress or "")
            if smtp_address:
                return smtp_address
        except Exception:
            pass
        return str(getattr(message, "SenderName", "") or "(발신자 정보 없음)")

    @staticmethod
    def _to_iso_string(value: Any) -> str:
        if hasattr(value, "isoformat"):
            return str(value.isoformat())
        return str(value or "")

    @staticmethod
    def _safe_filename(file_name: str) -> str:
        name = Path(file_name).name
        cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
        return cleaned or "attachment"
