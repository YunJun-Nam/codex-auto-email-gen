"""한국어와 영어 업무 메일을 교체 가능한 분석 엔진으로 정리합니다."""

import json
import logging
import re
from abc import ABC, abstractmethod
from datetime import date
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.models import AnalysisResult, MailItem

LOGGER = logging.getLogger("outlook_ai_assistant")

SYSTEM_PROMPT = """당신은 KCC Glass의 한국어 업무 메일 분석 비서입니다.
메일은 한국어, 영어 또는 두 언어가 섞여 있을 수 있습니다. 입력 언어와 관계없이
결과는 간결한 한국어로 작성하세요. 공사, 공무, 생산, 설비, 구매, 안전, 기타 중
하나로 분류하고 오늘 할 일, 이번 주 리스크, 추천 행동을 구체적인 행동 문장으로
작성하세요. 원문에 없는 사실은 추측하지 말고, 근거가 없으면 빈 목록 또는 null을
사용하세요. Notion 업무명은 원본 제목을 그대로 복사하지 말고 업무형 제목으로
바꾸세요."""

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
    """외부 API 없이 한글·영문 키워드로 구체적인 업무 분석을 제공합니다."""

    CATEGORY_KEYWORDS: Sequence[Tuple[str, Sequence[str]]] = (
        (
            "안전",
            (
                "안전",
                "작업허가",
                "위험성평가",
                "사고",
                "재해",
                "safety",
                "work permit",
                "risk assessment",
                "incident",
                "accident",
            ),
        ),
        (
            "구매",
            (
                "견적",
                "발주",
                "납기",
                "구매",
                "단가",
                "quotation",
                "quote",
                "purchase",
                "purchase order",
                " po ",
                "delivery",
                "lead time",
                "procurement",
            ),
        ),
        (
            "설비",
            (
                "설비",
                "장애",
                "알람",
                "고장",
                "정지",
                "보전",
                "equipment",
                "alarm",
                "breakdown",
                "failure",
                "maintenance",
                "shutdown",
                "machine",
            ),
        ),
        (
            "생산",
            (
                "생산",
                "수율",
                "품질",
                "라인",
                "공정",
                "production",
                "yield",
                "quality",
                "line",
                "process",
            ),
        ),
        (
            "공사",
            (
                "공사",
                "시공",
                "준공",
                "공정률",
                "construction",
                "installation",
                "commissioning",
                "contractor",
            ),
        ),
        (
            "공무",
            (
                "공무",
                "인허가",
                "대관",
                "계약",
                "permit",
                "approval",
                "authority",
                "contract",
            ),
        ),
    )
    HIGH_PRIORITY_KEYWORDS = (
        "긴급",
        "장애",
        "알람",
        "정지",
        "사고",
        "즉시",
        "urgent",
        "asap",
        "emergency",
        "breakdown",
        "alarm",
        "shutdown",
        "incident",
    )
    MEDIUM_PRIORITY_KEYWORDS = (
        "요청",
        "확인",
        "납기",
        "마감",
        "일정",
        "request",
        "confirm",
        "delivery",
        "deadline",
        "schedule",
    )
    QUOTE_KEYWORDS = ("견적", "quotation", "quote", "rfq")
    DELIVERY_KEYWORDS = ("납기", "delivery", "lead time", "due date")
    SAFETY_DOCUMENT_KEYWORDS = (
        "작업허가",
        "위험성평가",
        "work permit",
        "risk assessment",
    )

    def analyze(
        self, mail_item: MailItem, attachment_summary: str = ""
    ) -> AnalysisResult:
        source = " ".join(
            [mail_item.subject, mail_item.body, attachment_summary]
        ).strip()
        normalized = re.sub(r"\s+", " ", source)
        searchable = f" {normalized.casefold()} "

        priority = self._detect_priority(searchable)
        category = self._detect_category(searchable)
        due_date = self._extract_due_date(normalized)

        return AnalysisResult(
            summary=self._make_summary(mail_item),
            priority=priority,
            category=category,
            today_tasks=self._build_today_tasks(category, priority, searchable),
            weekly_risks=self._build_weekly_risks(category, searchable),
            recommended_actions=self._build_recommended_actions(
                category, searchable
            ),
            due_date=due_date,
            notion_task_name=self._build_task_name(
                category, mail_item.subject, searchable
            ),
        )

    def _detect_priority(self, text: str) -> str:
        if self._contains_any(text, self.HIGH_PRIORITY_KEYWORDS):
            return "높음"
        if self._contains_any(text, self.MEDIUM_PRIORITY_KEYWORDS):
            return "보통"
        return "낮음"

    def _detect_category(self, text: str) -> str:
        for category, keywords in self.CATEGORY_KEYWORDS:
            if self._contains_any(text, keywords):
                return category
        return "기타"

    def _build_today_tasks(
        self, category: str, priority: str, text: str
    ) -> List[str]:
        tasks: List[str] = []
        if priority == "높음":
            tasks.append("긴급 원인과 현재 영향을 먼저 확인하고 담당자에게 공유하세요.")

        if category == "구매":
            if self._contains_any(text, self.QUOTE_KEYWORDS):
                tasks.append("견적서 접수 여부와 요청 사양·수량을 확인하세요.")
            if self._contains_any(text, self.DELIVERY_KEYWORDS):
                tasks.append("요청 납기와 공급사 회신 일정을 비교하세요.")
            if not tasks or (priority == "높음" and len(tasks) == 1):
                tasks.append("구매 요청 품목, 수량, 단가와 승인 필요 여부를 확인하세요.")
        elif category == "안전":
            tasks.append("작업허가서와 위험성평가 필요 여부를 확인하세요.")
            tasks.append("현장 안전 담당자와 즉시 공유할 사항을 확인하세요.")
        elif category == "설비":
            tasks.append("현장 설비 상태와 알람·정지 이력을 확인하세요.")
            tasks.append("점검 담당자와 복구 예상 시간을 확인하세요.")
        elif category == "생산":
            tasks.append("생산 계획, 품질 또는 수율에 미치는 영향을 확인하세요.")
        elif category == "공사":
            tasks.append("공사 일정, 시공 범위와 현장 준비 상태를 확인하세요.")
        elif category == "공무":
            tasks.append("인허가·계약·대관 일정과 필요한 문서를 확인하세요.")
        else:
            tasks.append("요청 사항, 담당자와 필요한 완료 일정을 확인하세요.")
        return self._unique(tasks)

    def _build_weekly_risks(self, category: str, text: str) -> List[str]:
        risks = {
            "구매": "견적 또는 납기 회신 지연으로 일정이 늦어질 수 있습니다.",
            "안전": "허가와 위험성평가 누락 시 작업 중단 또는 안전사고 위험이 있습니다.",
            "설비": "점검과 복구 지연 시 설비 정지 또는 생산 차질 위험이 있습니다.",
            "생산": "생산 계획·품질 문제 대응 지연 시 목표 달성에 영향이 있습니다.",
            "공사": "자재·인력·승인 지연 시 공사 일정이 밀릴 수 있습니다.",
            "공무": "인허가·계약 문서 지연 시 후속 일정에 영향이 있습니다.",
            "기타": "담당자와 완료 일정이 불명확하면 대응이 지연될 수 있습니다.",
        }
        result = [risks[category]]
        if self._contains_any(text, self.DELIVERY_KEYWORDS):
            result.append("납기 변경 여부를 이번 주 일정에 반영해야 합니다.")
        return self._unique(result)

    def _build_recommended_actions(self, category: str, text: str) -> List[str]:
        actions = {
            "구매": "구매 담당자와 공급사 회신 기한을 정해 추적하세요.",
            "안전": "안전 담당자에게 작업 조건을 공유하고 승인 여부를 기록하세요.",
            "설비": "점검 결과와 복구 계획을 생산 담당자에게 공유하세요.",
            "생산": "영향받는 생산 계획과 대응안을 관련 부서에 공유하세요.",
            "공사": "시공사와 일정·작업 범위·선행 조건을 재확인하세요.",
            "공무": "필요 문서와 승인 주체를 확인하고 마감일을 등록하세요.",
            "기타": "메일 요청사항을 업무 단위로 나누고 담당자를 지정하세요.",
        }
        result = [actions[category]]
        if self._contains_any(text, self.SAFETY_DOCUMENT_KEYWORDS):
            result.insert(0, "작업 전 허가서와 위험성평가 문서를 확보하세요.")
        return self._unique(result)

    def _build_task_name(self, category: str, subject: str, text: str) -> str:
        if self._contains_any(text, self.QUOTE_KEYWORDS):
            action = "견적서 접수 및 검토"
        elif self._contains_any(text, self.DELIVERY_KEYWORDS):
            action = "납기 일정 및 지연 가능성 확인"
        elif category == "안전":
            action = "작업허가 및 위험성평가 확인"
        elif category == "설비":
            action = "설비 상태 점검 및 복구계획 확인"
        elif category == "생산":
            action = "생산 영향 및 대응계획 확인"
        elif category == "공사":
            action = "공사 일정 및 현장 준비사항 확인"
        elif category == "공무":
            action = "인허가·계약 후속조치 확인"
        else:
            action = "메일 요청사항 확인 및 후속조치"

        detail = self._clean_subject(subject)
        if detail:
            return f"[{category}] {action} - {detail[:50]}"
        return f"[{category}] {action}"

    @staticmethod
    def _extract_due_date(text: str) -> Optional[str]:
        match = re.search(r"(20\d{2})[./-](\d{1,2})[./-](\d{1,2})", text)
        if not match:
            return None
        year, month, day = (int(value) for value in match.groups())
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            return None

    @staticmethod
    def _make_summary(mail_item: MailItem) -> str:
        body = re.sub(r"\s+", " ", mail_item.body).strip()
        if not body:
            return f"제목 '{mail_item.subject}'의 메일입니다."
        suffix = "..." if len(body) > 300 else ""
        return body[:300] + suffix

    @staticmethod
    def _clean_subject(subject: str) -> str:
        cleaned = re.sub(
            r"^\s*((re|fw|fwd)\s*:\s*)+",
            "",
            subject,
            flags=re.IGNORECASE,
        )
        cleaned = re.sub(r"\[(external|외부)\]", "", cleaned, flags=re.IGNORECASE)
        return re.sub(r"\s+", " ", cleaned).strip(" -_:")

    @staticmethod
    def _contains_any(text: str, keywords: Sequence[str]) -> bool:
        return any(keyword.casefold() in text for keyword in keywords)

    @staticmethod
    def _unique(values: Sequence[str]) -> List[str]:
        return list(dict.fromkeys(value for value in values if value))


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
