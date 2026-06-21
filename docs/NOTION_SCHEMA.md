# Notion 업무 Data Source 설계

현재 Notion API는 페이지 생성과 조회에 `data_source_id`를 사용합니다. `.env`에는 `NOTION_DATA_SOURCE_ID`를 설정합니다.

## 필수 속성

| 속성명 | Notion 형식 | 값 |
|---|---|---|
| 업무명 | Title | AI가 만든 업무형 제목 |
| 상태 | Select | 기본값 `대기` |
| 우선순위 | Select | `높음`, `보통`, `낮음` |
| 업무분류 | Select | `공사`, `공무`, `생산`, `설비`, `구매`, `안전`, `기타` |
| 마감일 | Date | `YYYY-MM-DD`, 값이 있을 때만 전송 |
| 메일요약 | Rich text | 한국어 업무 요약 |
| 추천행동 | Rich text | 줄바꿈으로 연결한 추천 행동 |
| 원본메일제목 | Rich text | Outlook 제목 |
| 발신자 | Rich text | Outlook 발신자 |
| 메일ID | Rich text | Outlook EntryID, 중복 조회 기준 |
| 자동등록여부 | Checkbox | 자동 등록 시 `true` |
| 수신시간 | Date | Outlook 수신 시간 |

## 중복 방지

1. 새 페이지 생성 전 `메일ID equals EntryID` 조건으로 Data Source를 조회합니다.
2. 기존 페이지가 있으면 새 페이지를 만들지 않습니다.
3. 중복 메일의 Gmail 알림도 생략합니다.

## 설정 순서

1. Notion Integration을 만듭니다.
2. 대상 Data Source에 Integration 연결 권한을 줍니다.
3. 위 속성명과 형식을 정확히 만듭니다.
4. 로컬 `.env`에 `NOTION_TOKEN`과 `NOTION_DATA_SOURCE_ID`를 설정합니다.
5. `ENABLE_AUTO_NOTION=true`로 바꿉니다.

## 오류 확인

- 속성명이 표와 정확히 같은가?
- Integration이 Data Source에 연결되어 있는가?
- Database ID가 아니라 Data Source ID를 입력했는가?
- 메일ID 속성이 Rich text 형식인가?

공식 문서:

- 페이지 생성: https://developers.notion.com/reference/post-page
- Data Source 조회: https://developers.notion.com/reference/query-a-data-source
