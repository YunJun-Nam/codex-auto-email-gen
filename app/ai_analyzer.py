"""메일을 업무 정보로 변환하는 교체 가능한 분석 엔진입니다."""

import json
import logging
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from app.models import AnalysisResult, MailItem

LOGGER = logging.getLogger("outlook_ai_assistant")

SYSTEM_PROMPT = """당신은 KCC Glass의 한국어 업무 메일 분석 비서입니다.
메일과 첨부파일 요약을 읽고 공사, 공무, 생산, 설비, 구매, 안전, 기타 중 하나로
분류하세요. 추측은 최소화하고, 근거가 없으면 빈 목록 또는 null을 사용하세요.
오늘 할 일, 이번 주 리스크, 추천 행동은 짧고 실행 가능한 한국어로 작성하세요."""

ANALYSIS_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "summary": {"type": "string"},
        "priority": {"type": "string", "enum": ["높음", "보통", "낮음"]},
        "category": {
            "type": "string",
            "enum": ["공사", "공무", "생산", "설비", "구매", "안전", "기타"],
        },
        "today_tasks": {"type": "array", "items": {"type": "string"}},
        "weekly_risks": {"type": "array", "items": {"type": "string"}},
        "recommended_actions": {"type": "array", "items": {"type": "string"}},
        "due_date": {
            "anyOf": [
                {"type": "string", "description": "YYYY-MM-DD 형식"},
                {"type": "null"},
            ]
        },
        "notion_task_name": {"type": "string"},
    },
    "required": [
        "summary",
        "priority",
        "category",
        "today_tasks",
        "weekly_risks",
        "recommended_actions",
        "due_date",
        "notion_task_name",
    ],
}


class AnalysisError(RuntimeError):
    """AI 응답을 안전하게 사용할 수 없을 때 발생합니다."""


class BaseAnalyzer(ABC):
    """모든 분석 엔진이 따라야 하는 공통 인터페이스입니다."""

    @abstractmethod
    def analyze(
        self, mail_item: MailItem, attachment_summary: str = ""
    ) -> AnalysisResult:
        """메일과 첨부파일 요약을 분석합니다."""
        raise NotImplementedError


class RuleBasedAnalyzer(BaseAnalyzer):
    """외부 API 없이 키워드로 기본 업무 분석을 제공합니다."""

    CATEGORY_KEYWORDS = (
        ("안전", ("안전", "작업허가", "위험성평가", "사고", "재해")),
        ("구매", ("견적", "발주", "납기", "구매", "단가")),
        ("설비", ("설비", "장애", "알람", "고장", "정지", "보전")),
        ("생산", ("생산", "수율", "품질", "라인", "공정")),
        ("공사", ("공사", "시공", "준공", "공정률")),
        ("공무", ("공무", "인허가", "대관", "계약")),
    )
    HIGH_PRIORITY_KEYWORDS = ("긴급", "장애", "알람", "정지", "사고", "즉시")
    MEDIUM_PRIORITY_KEYWORDS = ("요청", "확인", "납기", "마감", "일정")

    def analyze(
        self, mail_item: MailItem, attachment_summary: str = ""
    ) -> AnalysisResult:
        source = " ".join(
            [mail_item.subject, mail_item.body, attachment_summary]
        ).strip()
        normalized = re.sub(r"\s+", " ", source)

        priority = self._detect_priority(normalized)
        category = self._detect_category(normalized)
        due_date = self._extract_due_date(normalized)
        summary = self._make_summary(mail_item)

        today_tasks = ["메일 내용을 확인하고 담당 여부와 대응 일정을 결정하세요."]
        recommended_actions = ["관련 담당자와 필요한 후속 조치를 확인하세요."]
        weekly_risks = []

        if priority == "높음":
            today_tasks.insert(0, "긴급 키워드가 포함된 원인을 우선 확인하세요.")
            weekly_risks.append("대응 지연 시 생산 또는 일정 차질 가능성이 있습니다.")
        if "납기" in normalized or "일정" in normalized:
            weekly_risks.append("납기 또는 일정 지연 가능성을 확인해야 합니다.")
        if category == "안전":
            recommended_actions.insert(0, "안전 담당자와 현장 조치 필요 여부를 확인하세요.")

        return AnalysisResult(
            summary=summary,
            priority=priority,
            category=category,
            today_tasks=today_tasks,
            weekly_risks=weekly_risks,
            recommended_actions=recommended_actions,
            due_date=due_date,
            notion_task_name=mail_item.subject.strip()[:100] or "메일 업무 확인",
        )

    def _detect_priority(self, text: str) -> str:
        if any(keyword in text for keyword in self.HIGH_PRIORITY_KEYWORDS):
            return "높음"
        if any(keyword in text for keyword in self.MEDIUM_PRIORITY_KEYWORDS):
            return "보통"
        return "낮음"

    def _detect_category(self, text: str) -> str:
        for category, keywords in self.CATEGORY_KEYWORDS:
            if any(keyword in text for keyword in keywords):
                return category
        return "기타"

    @staticmethod
    def _extract_due_date(text: str) -> Optional[str]:
        match = re.search(r"(20\d{2})[./-](\d{1,2})[./-](\d{1,2})", text)
        if not match:
            return None
        year, month, day = (int(value) for value in match.groups())
        try:
            from datetime import date

            return date(year, month, day).isoformat()
        except ValueError:
            return None

    @staticmethod
    def _make_summary(mail_item: MailItem) -> str:
        body = re.sub(r"\s+", " ", mail_item.body).strip()
        if not body:
            return f"제목 '{mail_item.subject}'의 메일입니다."
        suffix = "..." if len(body) > 240 else ""
        return body[:240] + suffix


class OpenAIAnalyzer(BaseAnalyzer):
    """OpenAI Responses API를 사용하는 분석기입니다.

    client를 주입할 수 있어 실제 API 호출 없이 단위 테스트할 수 있습니다.
    """

    def __init__(
        self,
        api_key: Optional[str],
        model: str = "gpt-5.5",
        client: Optional[Any] = None,
        fallback: Optional[BaseAnalyzer] = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self._client = client
        self.fallback = fallback

    def analyze(
        self, mail_item: MailItem, attachment_summary: str = ""
    ) -> AnalysisResult:
        try:
            return self._analyze_with_openai(mail_item, attachment_summary)
        except Exception as exc:
            LOGGER.error("OpenAI 분석 실패: error=%s", type(exc).__name__)
            if self.fallback is not None:
                return self.fallback.analyze(mail_item, attachment_summary)
            if isinstance(exc, AnalysisError):
                raise
            raise AnalysisError("OpenAI 업무 분석에 실패했습니다.") from exc

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not self.api_key:
            raise AnalysisError("OPENAI_API_KEY가 설정되지 않았습니다.")
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise AnalysisError("openai 패키지가 설치되어 있지 않습니다.") from exc
        self._client = OpenAI(api_key=self.api_key)
        return self._client

    def _analyze_with_openai(
        self, mail_item: MailItem, attachment_summary: str
    ) -> AnalysisResult:
        client = self._get_client()
        user_input = (
            f"메일 제목: {mail_item.subject}\n"
            f"메일 본문:\n{mail_item.body[:12000]}\n\n"
            f"첨부파일 요약:\n{attachment_summary[:8000] or '없음'}"
        )
        response = client.responses.create(
            model=self.model,
            instructions=SYSTEM_PROMPT,
            input=user_input,
            text={
                "format": {
                    "type": "json_schema",
                    "name": "work_analysis",
                    "strict": True,
                    "schema": ANALYSIS_JSON_SCHEMA,
                }
            },
        )
        output_text = getattr(response, "output_text", "")
        if not output_text:
            raise AnalysisError("OpenAI 응답에 분석 결과가 없습니다.")
        try:
            data = json.loads(output_text)
        except json.JSONDecodeError as exc:
            raise AnalysisError("OpenAI 응답이 올바른 JSON 형식이 아닙니다.") from exc
        return AnalysisResult.from_mapping(data)
