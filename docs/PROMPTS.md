# 한글·영문 GPT 업무 분석 프롬프트

## 목적

형식과 언어가 일정하지 않은 메일을 입력받아 한국어 업무 정보로 정규화합니다. 원문에 없는 내용을 추측하지 않고 UI, Notion, Gmail 요약에서 공통으로 사용할 JSON을 반환합니다.

## 시스템 지침

```text
당신은 KCC Glass의 한국어 업무 메일 분석 비서입니다.
메일은 한국어, 영어 또는 두 언어가 섞여 있을 수 있습니다. 입력 언어와 관계없이
결과는 간결한 한국어로 작성하세요. 공사, 공무, 생산, 설비, 구매, 안전, 기타 중
하나로 분류하고 오늘 할 일, 이번 주 리스크, 추천 행동을 구체적인 행동 문장으로
작성하세요. 원문에 없는 사실은 추측하지 말고, 근거가 없으면 빈 목록 또는 null을
사용하세요. Notion 업무명은 원본 제목을 그대로 복사하지 말고 업무형 제목으로
바꾸세요.
```

## 입력 최소화

- 메일 제목
- 메일 본문 최대 12,000자
- 첨부파일 요약 최대 8,000자

발신자 이메일과 수신 시간은 OpenAI에 보내지 않습니다.

## JSON 출력

```json
{
  "summary": "한국어 업무 요약",
  "priority": "높음 | 보통 | 낮음",
  "category": "공사 | 공무 | 생산 | 설비 | 구매 | 안전 | 기타",
  "today_tasks": ["구체적인 오늘 할 일"],
  "weekly_risks": ["업무 유형별 이번 주 리스크"],
  "recommended_actions": ["구체적인 추천 행동"],
  "due_date": "YYYY-MM-DD 또는 null",
  "notion_task_name": "[업무분류] 행동 중심 업무명"
}
```

## 평가 예시

- `quotation`, `quote`, `견적` → 견적서 접수·사양·수량 확인
- `delivery`, `lead time`, `납기` → 납기 지연 가능성 확인
- `work permit`, `risk assessment`, `작업허가` → 안전 문서 확인
- `alarm`, `shutdown`, `설비 정지` → 현장 점검과 복구 계획 확인

OpenAI 실패 또는 JSON 검증 실패 시 같은 데이터 형식을 반환하는 규칙 기반 분석기로 대체합니다.

공식 Structured Outputs 문서: https://developers.openai.com/api/docs/guides/structured-outputs
