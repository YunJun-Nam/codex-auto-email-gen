# Notion 업무 DB 설계

Notion 데이터베이스의 속성명을 아래와 정확히 맞춥니다.

| 속성명 | Notion 형식 | 값 |
|---|---|---|
| 업무명 | Title | AI 업무명 또는 원본 제목 |
| 상태 | Select | 기본값 `대기` |
| 우선순위 | Select | `높음`, `보통`, `낮음` |
| 업무분류 | Select | `공사`, `공무`, `생산`, `설비`, `구매`, `안전`, `기타` |
| 마감일 | Date | `YYYY-MM-DD`, 값이 있을 때만 전송 |
| 메일요약 | Rich text | 업무 요약 |
| 추천행동 | Rich text | 줄바꿈으로 연결한 추천 행동 |
| 원본메일제목 | Rich text | Outlook 제목 |
| 발신자 | Rich text | Outlook 발신자 |

## 설정

1. Notion Integration을 만들고 대상 DB에 연결 권한을 줍니다.
2. `.env`의 `NOTION_TOKEN`과 `NOTION_DATABASE_ID`에 로컬 값을 설정합니다.
3. 실제 값은 Git에 커밋하지 않습니다.

## 알림

MVP는 `마감일` Date 속성을 전송합니다. Notion API가 지원하지 않는 UI 전용 알림 기능은 자동 설정하지 않습니다. 알림이 필요하면 Notion 화면에서 Date 속성의 알림을 설정합니다.

## 오류 확인

“DB 속성명과 연결 설정을 확인하세요” 메시지가 나오면 다음을 확인합니다.

- 속성명이 표와 완전히 같은가?
- 속성 형식이 Title, Select, Date, Rich text와 같은가?
- Integration이 DB에 연결되어 있는가?
- Database ID가 올바른가?
