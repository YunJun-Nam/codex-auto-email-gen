"""Outlook AI 업무 비서의 전체 자동 처리 흐름을 연결합니다."""

import threading
from typing import List

from app.ai_analyzer import BaseAnalyzer, OpenAIAnalyzer, RuleBasedAnalyzer
from app.alert_sender import AlertSender
from app.attachment_reader import read_attachment
from app.config import AppConfig, ConfigurationError, load_config
from app.logger import setup_logger
from app.models import (
    AnalysisResult,
    MailItem,
    MailProcessingStatus,
    OperationResult,
)
from app.notion_writer import NotionWriter
from app.outlook_watcher import OutlookWatcher
from app.ui import WorkAssistantUI


class WorkAssistantApp:
    """세부 구현 없이 감지·분석·등록·알림 순서만 조정합니다."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.logger = setup_logger(config.log_dir)
        self.analyzer = self._build_analyzer(config)
        self.notion_writer = NotionWriter(
            token=config.notion_token,
            data_source_id=config.notion_data_source_id,
        )
        self.alert_sender = AlertSender(
            enabled=config.enable_email_alert,
            sender_account=config.work_email_account,
            recipient=config.alert_email_to,
        )
        self.watcher = OutlookWatcher(
            attachment_dir=config.attachment_dir,
            work_email_account=config.work_email_account,
            watch_interval_sec=config.watch_interval_sec,
            supported_extensions=config.supported_extensions,
            max_attachment_size_mb=config.max_attachment_size_mb,
        )
        self.ui = WorkAssistantUI(on_close=self.watcher.stop)

    def run(self) -> None:
        """Outlook 감시 스레드와 Tkinter UI를 시작합니다."""
        watcher_thread = threading.Thread(
            target=self.watcher.start_watch,
            args=(self._process_mail,),
            daemon=True,
        )
        watcher_thread.start()
        self.ui.run()

    def _process_mail(self, mail_item: MailItem) -> None:
        """신규 메일을 분석하고 자동 등록·알림 결과를 UI에 반영합니다."""
        self.ui.set_status("신규 메일을 분석하는 중입니다.")
        mail_item.processing_status = "analyzing"

        try:
            attachment_summary = self._read_attachments(mail_item)
            analysis = self.analyzer.analyze(mail_item, attachment_summary)
            mail_item.processing_status = "analyzed"

            processing_status = MailProcessingStatus(
                mail_id=mail_item.mail_id,
                notion_result=(
                    OperationResult.pending("Notion 등록: 처리 중")
                    if self.config.enable_auto_notion
                    else OperationResult.skip("Notion 등록: 비활성화")
                ),
                alert_result=(
                    OperationResult.pending("Gmail 알림: 처리 대기")
                    if self.config.enable_email_alert
                    else OperationResult.skip("Gmail 알림: 비활성화")
                ),
            )
            self.ui.add_mail_card(mail_item, analysis, processing_status)

            processing_status.notion_result = self._auto_register_notion(
                mail_item, analysis
            )
            self.ui.update_processing_status(processing_status)

            if (
                self.config.enable_auto_notion
                and processing_status.notion_result.skipped
            ):
                processing_status.alert_result = OperationResult.skip(
                    "Gmail 알림: 이미 처리한 메일이므로 생략"
                )
            else:
                processing_status.alert_result = self.alert_sender.send_alert(
                    mail_item,
                    analysis,
                    processing_status.notion_result,
                )
            self.ui.update_processing_status(processing_status)

            has_failure = (
                not processing_status.notion_result.success
                and not processing_status.notion_result.skipped
            ) or (
                not processing_status.alert_result.success
                and not processing_status.alert_result.skipped
            )
            mail_item.processing_status = (
                "completed_with_errors" if has_failure else "completed"
            )
            self.ui.set_status(
                "자동 처리 중 일부 실패가 있습니다."
                if has_failure
                else "메일 자동 처리가 완료되었습니다."
            )
        except Exception as exc:
            mail_item.processing_status = "failed"
            self.logger.error(
                "신규 메일 자동 처리 실패: error=%s", type(exc).__name__
            )
            self.ui.set_status(
                "메일 분석에 실패했습니다. 로그에서 오류 종류를 확인하세요."
            )

    def _read_attachments(self, mail_item: MailItem) -> str:
        summaries: List[str] = []
        for attachment in mail_item.attachments:
            if attachment.file_path:
                attachment.summary = read_attachment(
                    attachment.file_path,
                    max_size_mb=self.config.max_attachment_size_mb,
                )
            elif attachment.error:
                attachment.summary = attachment.error
            if attachment.summary:
                summaries.append(
                    f"[{attachment.file_name}]\n{attachment.summary}"
                )
        return "\n\n".join(summaries)

    def _auto_register_notion(
        self, mail_item: MailItem, analysis_result: AnalysisResult
    ) -> OperationResult:
        if not self.config.enable_auto_notion:
            return OperationResult.skip("Notion 등록: 비활성화")
        return self.notion_writer.create_task(mail_item, analysis_result)

    @staticmethod
    def _build_analyzer(config: AppConfig) -> BaseAnalyzer:
        rule_analyzer = RuleBasedAnalyzer()
        if not config.use_openai:
            return rule_analyzer
        return OpenAIAnalyzer(
            api_key=config.openai_api_key,
            model=config.openai_model,
            fallback=rule_analyzer,
        )


def main() -> int:
    """환경설정을 읽고 애플리케이션을 시작합니다."""
    try:
        config = load_config()
        WorkAssistantApp(config).run()
        return 0
    except ConfigurationError as exc:
        print(f"설정 오류: {exc}")
        return 2
    except Exception as exc:
        print(f"프로그램 시작 실패: {type(exc).__name__}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
