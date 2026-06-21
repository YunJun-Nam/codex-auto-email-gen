"""외부 API 호출 없이 한글·영문 분석 엔진을 검증합니다."""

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
    def test_builds_specific_purchase_tasks(self) -> None:
        mail = make_mail(
            "RE: 긴급 발주 납기 확인",
            "부품 quotation과 delivery를 2026-06-25까지 확인 바랍니다.",
        )

        result = RuleBasedAnalyzer().analyze(mail)

        self.assertEqual(result.priority, "높음")
        self.assertEqual(result.category, "구매")
        self.assertEqual(result.due_date, "2026-06-25")
        self.assertTrue(any("견적서 접수" in task for task in result.today_tasks))
        self.assertTrue(any("납기" in task for task in result.today_tasks))
        self.assertIn("[구매]", result.notion_task_name)
        self.assertIn("견적서 접수 및 검토", result.notion_task_name)

    def test_analyzes_english_safety_mail_in_korean(self) -> None:
        result = RuleBasedAnalyzer().analyze(
            make_mail(
                "Urgent work permit review",
                "Please check the safety risk assessment before construction.",
            )
        )

        self.assertEqual(result.category, "안전")
        self.assertEqual(result.priority, "높음")
        self.assertTrue(any("작업허가서" in task for task in result.today_tasks))
        self.assertTrue(any("안전" in risk for risk in result.weekly_risks))

    def test_analyzes_english_equipment_alarm(self) -> None:
        result = RuleBasedAnalyzer().analyze(
            make_mail(
                "Line equipment alarm",
                "Machine shutdown detected. Maintenance support is required.",
            )
        )
        self.assertEqual(result.category, "설비")
        self.assertEqual(result.priority, "높음")
        self.assertTrue(any("현장 설비" in task for task in result.today_tasks))

    def test_uses_other_category_without_known_keywords(self) -> None:
        result = RuleBasedAnalyzer().analyze(make_mail("Hello", "General notice."))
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
            "notion_task_name": "[구매] 부품 납기 확인",
        }
        client = FakeOpenAIClient(json.dumps(payload, ensure_ascii=False))
        analyzer = OpenAIAnalyzer(api_key=None, client=client)

        result = analyzer.analyze(make_mail("Delivery check", "Please confirm."))

        self.assertEqual(result.summary, payload["summary"])
        self.assertEqual(result.notion_task_name, payload["notion_task_name"])
        request = client.responses.last_request
        self.assertEqual(request["text"]["format"]["type"], "json_schema")
        self.assertNotIn("sender@example.test", request["input"])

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
