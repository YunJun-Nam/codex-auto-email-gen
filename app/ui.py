"""Tkinter 기반 메일 카드와 자동화 처리 상태 화면입니다."""

import copy
import queue
import tkinter as tk
from tkinter import ttk
from typing import Callable, Dict, Optional, Tuple

from app.models import AnalysisResult, MailItem, MailProcessingStatus


class WorkAssistantUI:
    """메일 분석 결과와 Notion/Gmail 자동 처리 상태를 표시합니다."""

    def __init__(
        self,
        on_close: Optional[Callable[[], None]] = None,
        root: Optional[tk.Tk] = None,
    ) -> None:
        self.on_close = on_close
        self.root = root or tk.Tk()
        self.root.title("KCC AI 업무 브리핑")
        self.root.geometry("900x700")
        self._events: "queue.Queue[Tuple[str, object]]" = queue.Queue()
        self._status = tk.StringVar(value="Outlook 신규 메일을 기다리는 중입니다.")
        self._integration_status: Dict[
            str, Tuple[tk.StringVar, tk.StringVar]
        ] = {}

        self._build_layout()
        self.root.protocol("WM_DELETE_WINDOW", self._handle_close)

    def _build_layout(self) -> None:
        header = ttk.Label(
            self.root,
            text="KCC AI 업무 브리핑",
            font=("맑은 고딕", 18, "bold"),
        )
        header.pack(fill="x", padx=16, pady=(16, 8))

        container = ttk.Frame(self.root)
        container.pack(fill="both", expand=True, padx=16, pady=8)

        self._canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            container, orient="vertical", command=self._canvas.yview
        )
        self._cards = ttk.Frame(self._canvas)
        self._cards.bind(
            "<Configure>",
            lambda _event: self._canvas.configure(
                scrollregion=self._canvas.bbox("all")
            ),
        )
        self._canvas.create_window((0, 0), window=self._cards, anchor="nw")
        self._canvas.configure(yscrollcommand=scrollbar.set)
        self._canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        status_frame = ttk.Frame(self.root)
        status_frame.pack(fill="x", padx=16, pady=(4, 16))
        ttk.Separator(status_frame).pack(fill="x", pady=(0, 8))
        ttk.Label(status_frame, textvariable=self._status).pack(anchor="w")

    def add_mail_card(
        self,
        mail_item: MailItem,
        analysis_result: AnalysisResult,
        processing_status: MailProcessingStatus,
    ) -> None:
        """백그라운드 스레드에서도 안전하게 카드 추가를 요청합니다."""
        self._events.put(
            (
                "mail",
                (
                    mail_item,
                    analysis_result,
                    copy.deepcopy(processing_status),
                ),
            )
        )

    def update_processing_status(
        self, processing_status: MailProcessingStatus
    ) -> None:
        """Notion과 Gmail 자동 처리 결과 갱신을 요청합니다."""
        self._events.put(
            ("integration_status", copy.deepcopy(processing_status))
        )

    def set_status(self, message: str) -> None:
        """하단 상태 문구 변경을 UI 스레드로 전달합니다."""
        self._events.put(("status", message))

    def run(self) -> None:
        """Tkinter 이벤트 루프를 시작합니다."""
        self.root.after(100, self._drain_events)
        self.root.mainloop()

    def _drain_events(self) -> None:
        while True:
            try:
                event_type, payload = self._events.get_nowait()
            except queue.Empty:
                break

            if event_type == "mail":
                mail_item, analysis_result, processing_status = payload  # type: ignore[misc]
                self._render_mail_card(
                    mail_item, analysis_result, processing_status
                )
            elif event_type == "integration_status":
                self._render_processing_status(payload)  # type: ignore[arg-type]
            elif event_type == "status":
                self._status.set(str(payload))

        if self.root.winfo_exists():
            self.root.after(100, self._drain_events)

    def _render_mail_card(
        self,
        mail_item: MailItem,
        analysis_result: AnalysisResult,
        processing_status: MailProcessingStatus,
    ) -> None:
        card = ttk.LabelFrame(self._cards, text=mail_item.subject)
        card.pack(fill="x", padx=6, pady=6)

        meta = f"발신자: {mail_item.sender}  |  수신: {mail_item.received_at}"
        ttk.Label(card, text=meta).pack(anchor="w", padx=10, pady=(8, 4))

        details = (
            f"요약: {analysis_result.summary}\n"
            f"긴급도: {analysis_result.priority}\n"
            f"업무 분류: {analysis_result.category}\n"
            f"오늘 할 일: {self._join(analysis_result.today_tasks)}\n"
            f"이번 주 리스크: {self._join(analysis_result.weekly_risks)}\n"
            f"추천 행동: {self._join(analysis_result.recommended_actions)}"
        )
        ttk.Label(
            card,
            text=details,
            justify="left",
            wraplength=800,
        ).pack(anchor="w", padx=10, pady=4)

        notion_var = tk.StringVar(value=processing_status.notion_result.message)
        alert_var = tk.StringVar(value=processing_status.alert_result.message)
        self._integration_status[mail_item.mail_id] = (notion_var, alert_var)

        integration_frame = ttk.Frame(card)
        integration_frame.pack(fill="x", padx=10, pady=(4, 10))
        ttk.Label(integration_frame, textvariable=notion_var).pack(anchor="w")
        ttk.Label(integration_frame, textvariable=alert_var).pack(anchor="w")

    def _render_processing_status(
        self, processing_status: MailProcessingStatus
    ) -> None:
        variables = self._integration_status.get(processing_status.mail_id)
        if variables is None:
            return
        notion_var, alert_var = variables
        notion_var.set(processing_status.notion_result.message)
        alert_var.set(processing_status.alert_result.message)

    def _handle_close(self) -> None:
        if self.on_close is not None:
            self.on_close()
        self.root.destroy()

    @staticmethod
    def _join(values: list) -> str:
        return ", ".join(str(value) for value in values) if values else "없음"
