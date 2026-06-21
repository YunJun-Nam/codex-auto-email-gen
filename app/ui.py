"""Tkinter 기반의 단순한 메일 카드 사용자 화면입니다."""

import queue
import threading
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional, Tuple

from app.models import AnalysisResult, MailItem

RegisterCallback = Callable[[MailItem, AnalysisResult], Tuple[bool, str]]


class WorkAssistantUI:
    """메일 분석 결과를 표시하고 Notion 등록 선택을 받습니다."""

    def __init__(
        self,
        on_register_notion: RegisterCallback,
        on_close: Optional[Callable[[], None]] = None,
        root: Optional[tk.Tk] = None,
    ) -> None:
        self.on_register_notion = on_register_notion
        self.on_close = on_close
        self.root = root or tk.Tk()
        self.root.title("KCC AI 업무 브리핑")
        self.root.geometry("900x700")
        self._events: "queue.Queue[Tuple[str, object]]" = queue.Queue()
        self._status = tk.StringVar(value="Outlook 신규 메일을 기다리는 중입니다.")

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
        self, mail_item: MailItem, analysis_result: AnalysisResult
    ) -> None:
        """백그라운드 스레드에서도 안전하게 카드 추가를 요청합니다."""
        self._events.put(("mail", (mail_item, analysis_result)))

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
                mail_item, analysis_result = payload  # type: ignore[misc]
                self._render_mail_card(mail_item, analysis_result)
            elif event_type == "status":
                self._status.set(str(payload))
            elif event_type == "registration":
                button, success, message = payload  # type: ignore[misc]
                button.configure(state="normal")
                self._status.set(str(message))

        if self.root.winfo_exists():
            self.root.after(100, self._drain_events)

    def _render_mail_card(
        self, mail_item: MailItem, analysis_result: AnalysisResult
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

        button = ttk.Button(card, text="Notion 등록")
        button.configure(
            command=lambda: self._start_registration(
                button, mail_item, analysis_result
            )
        )
        button.pack(anchor="e", padx=10, pady=(4, 10))

    def _start_registration(
        self,
        button: ttk.Button,
        mail_item: MailItem,
        analysis_result: AnalysisResult,
    ) -> None:
        button.configure(state="disabled")
        self._status.set("Notion에 업무를 등록하는 중입니다.")

        def worker() -> None:
            success, message = self.on_register_notion(mail_item, analysis_result)
            self._events.put(("registration", (button, success, message)))

        threading.Thread(target=worker, daemon=True).start()

    def _handle_close(self) -> None:
        if self.on_close is not None:
            self.on_close()
        self.root.destroy()

    @staticmethod
    def _join(values: list) -> str:
        return ", ".join(str(value) for value in values) if values else "없음"
