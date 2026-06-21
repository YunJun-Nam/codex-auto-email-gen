"""Outlook AI 업무 비서의 전체 모듈을 연결하는 실행 진입점입니다."""

import threading
from typing import List

from app.ai_analyzer import BaseAnalyzer, OpenAIAnalyzer, RuleBasedAnalyzer
from app.attachment_reader import read_attachment
from app.config import AppConfig, ConfigurationError, load_config
from app.logger import setup_logger
from app.models import AnalysisResult, MailItem
from app.notion_writer import NotionWriter
from app.outlook_watcher import OutlookWatcher
from app.ui import WorkAssistantUI


class WorkAssistantApp:
    """세부 구현 없이 각 모듈의 실행 순서만 조정합니다."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.logger = setup_logger(config.log_dir)
        self.analyzer = self._build_analyzer(config)
        self.notion_writer = NotionWriter(
            token=config.notion_token,
            database_id=config.notion_database_id,
        )
        self.watcher = OutlookWatcher(
            attachment_dir=config.attachment_dir,
            watch_interval_sec=config.watch_interval_sec,
            supported_extensions=config.supported_extensions,
            max_attachment_size_mb=config.max_attachment_size_mb,
        )
        self.ui = WorkAssistantUI(
            on_register_notion=self._register_notion,
            on_close=self.watcher.stop,
        )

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
        """신규 메일의 첨부파일을 읽고 분석한 뒤 UI로 전달합니다."""
        self.ui.set_status("신규 메일을 분석하는 중입니다.")
        try:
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

            analysis = self.analyzer.analyze(
                mail_item,
                attachment_summary="\n\n".join(summaries),
            )
            self.ui.add_mail_card(mail_item, analysis)
            self.ui.set_status("메일 분석이 완료되었습니다.")
        except Exception as exc:
            self.logger.error(
                "신규 메일 분석 실패: error=%s", type(exc).__name__
            )
            self.ui.set_status(
                "메일 분석에 실패했습니다. 로그에서 오류 종류를 확인하세요."
            )

    def _register_notion(
        self, mail_item: MailItem, analysis_result: AnalysisResult
    ):
        """사용자가 누른 버튼 요청만 Notion 모듈로 전달합니다."""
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
        # GUI 생성 전 오류도 전체 traceback 대신 쉬운 메시지로 안내합니다.
        print(f"프로그램 시작 실패: {type(exc).__name__}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
