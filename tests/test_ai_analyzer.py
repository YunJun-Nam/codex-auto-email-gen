"""외부 API 호출 없이 분석 엔진을 검증합니다."""

import json
import unittest
from types import SimpleNamespace

from app.ai_analyzer import OpenAIAnalyzer, RuleBasedAnalyzer
from app.models import MailItem


def make_mail(subject: str, body: str) -> MailItem:
    return MailItem(
        mail_id="fake-mail-id",
        subject=subject,
        sender="sender@example.test",
        received_at="2026-06-21T09:00:00",
        body=body,
    )


class FakeResponses:
    def __init__(self, output_text: str) -> None:
        self.output_text = output_text
        self.last_request = None

    def create(self, **kwargs):
        self.last_request = kwargs
        return SimpleNamespace(output_text=self.output_text)


class FakeOpenAIClient:
    def __init__(self, output_text: str) -> None:
        self.responses = FakeResponses(output_text)


class RuleBasedAnalyzerTests(unittest.TestCase):
    def test_detects_high_priority_and_purchase_category(self) -> None:
        mail = make_mail(
            "긴급 발주 납기 확인",
            "설비 부품 견적과 발주를 2026-06-25까지 확인 바랍니다.",
        )

        result = RuleBasedAnalyzer().analyze(mail)

        self.assertEqual(result.priority, "높음")
        self.assertEqual(result.category, "구매")
        self.assertEqual(result.due_date, "2026-06-25")
        self.assertTrue(result.today_tasks)

    def test_uses_other_category_without_known_keywords(self) -> None:
        result = RuleBasedAnalyzer().analyze(make_mail("안녕하세요", "일반 안내입니다."))
        self.assertEqual(result.category, "기타")
        self.assertEqual(result.priority, "낮음")


class OpenAIAnalyzerTests(unittest.TestCase):
    def test_parses_structured_json_response(self) -> None:
        payload = {
            "summary": "납기 확인 요청입니다.",
            "priority": "보통",
            "category": "구매",
            "today_tasks": ["납기 확인"],
            "weekly_risks": ["납기 지연"],
            "recommended_actions": ["구매 담당자 확인"],
            "due_date": "2026-06-25",
            "notion_task_name": "부품 납기 확인",
        }
        client = FakeOpenAIClient(json.dumps(payload, ensure_ascii=False))
        analyzer = OpenAIAnalyzer(api_key=None, client=client)

        result = analyzer.analyze(make_mail("납기 확인", "확인 요청"))

        self.assertEqual(result.summary, payload["summary"])
        self.assertEqual(result.notion_task_name, payload["notion_task_name"])
        request = client.responses.last_request
        self.assertEqual(
            request["text"]["format"]["type"],
            "json_schema",
        )

    def test_invalid_json_uses_rule_based_fallback(self) -> None:
        analyzer = OpenAIAnalyzer(
            api_key=None,
            client=FakeOpenAIClient("not-json"),
            fallback=RuleBasedAnalyzer(),
        )

        result = analyzer.analyze(make_mail("안전 작업허가 요청", "긴급 확인"))

        self.assertEqual(result.category, "안전")
        self.assertEqual(result.priority, "높음")


if __name__ == "__main__":
    unittest.main()
