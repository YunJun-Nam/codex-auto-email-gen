"""공통 데이터 모델의 JSON 변환을 검증합니다."""

import unittest

from app.models import AnalysisResult


class AnalysisResultTests(unittest.TestCase):
    def test_builds_from_mapping(self) -> None:
        result = AnalysisResult.from_mapping(
            {
                "summary": "요약",
                "priority": "보통",
                "category": "기타",
                "today_tasks": ["확인"],
                "weekly_risks": None,
                "recommended_actions": "담당자 확인",
                "due_date": None,
                "notion_task_name": "테스트 업무",
            }
        )
        self.assertEqual(result.today_tasks, ["확인"])
        self.assertEqual(result.weekly_risks, [])
        self.assertEqual(result.recommended_actions, ["담당자 확인"])

    def test_requires_core_fields(self) -> None:
        with self.assertRaises(ValueError):
            AnalysisResult.from_mapping({"summary": "요약"})


if __name__ == "__main__":
    unittest.main()
