# GPT 업무 분석 프롬프트

## 목적

메일 본문과 첨부파일 요약을 한국어 업무 정보로 변환합니다. 회사 자료에 없는 내용을 추측하지 않고 UI와 Notion에서 바로 사용할 수 있는 JSON을 반환합니다.

## 시스템 지침

```text
당신은 KCC Glass의 한국어 업무 메일 분석 비서입니다.
메일과 첨부파일 요약을 읽고 공사, 공무, 생산, 설비, 구매, 안전, 기타 중 하나로
분류하세요. 추측은 최소화하고, 근거가 없으면 빈 목록 또는 null을 사용하세요.
오늘 할 일, 이번 주 리스크, 추천 행동은 짧고 실행 가능한 한국어로 작성하세요.
```

## 입력

- 메일 제목
- 발신자
- 수신 시간
- 메일 본문
- 첨부파일 텍스트 요약

메일 본문은 최대 12,000자, 첨부파일 요약은 최대 8,000자로 제한합니다.

## JSON 출력

```json
{
  "summary": "메일 요약",
  "priority": "높음 | 보통 | 낮음",
  "category": "공사 | 공무 | 생산 | 설비 | 구매 | 안전 | 기타",
  "today_tasks": ["오늘 할 일"],
  "weekly_risks": ["이번 주 리스크"],
  "recommended_actions": ["추천 행동"],
  "due_date": "YYYY-MM-DD 또는 null",
  "notion_task_name": "Notion 등록용 업무명"
}
```

구현은 OpenAI Responses API의 `text.format` JSON Schema Structured Outputs를 사용합니다. JSON 변환이나 필수 필드 검증에 실패하면 규칙 기반 분석기로 대체합니다.

## 프롬프트 변경 원칙

- 실제 회사 메일을 문서 예제로 넣지 않습니다.
- 새로운 분류를 추가할 때 코드의 JSON Schema와 테스트도 함께 변경합니다.
- 잘못된 추측이 확인되면 설명을 늘리기 전에 가짜 평가 사례를 먼저 추가합니다.
- OpenAI 공식 Structured Outputs 문서: https://developers.openai.com/api/docs/guides/structured-outputs
