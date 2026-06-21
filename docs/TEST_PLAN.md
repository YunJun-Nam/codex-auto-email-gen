# 테스트 계획

## 공통 원칙

- 실제 회사 메일과 실제 이메일 주소를 테스트 코드에 넣지 않습니다.
- Outlook, OpenAI, Notion, Gmail은 가짜 객체로 자동 테스트합니다.
- 실제 외부 전송은 별도 테스트 계정과 사용자 확인 후 수동 테스트합니다.

## 자동 테스트

```powershell
python -m unittest discover -s tests -v
```

| 모듈 | 확인 항목 |
|---|---|
| config | 자동화 기본값, 필수 환경변수, 이메일 형식 |
| models | 분석 결과, 알림 메시지, 처리 상태 |
| outlook_watcher | 전체 계정 조회, 업무 계정 필터, 메일 추출 |
| attachment_reader | PDF·Excel·PPT·이미지, 실패 계속 처리 |
| ai_analyzer | 한글·영문 분류, 구체적 할 일·리스크, OpenAI fallback |
| notion_writer | Data Source parent, 메일ID 중복, 자동 등록 속성 |
| alert_sender | 발신 계정 강제, 요약 발송, 원문 미포함 |
| main | 분석 → UI → Notion → Gmail 순서와 중복 생략 |

## 수동 테스트 순서

1. 외부 자동화를 모두 끄고 업무 계정 필터와 UI만 확인합니다.
2. 별도 Notion 테스트 Data Source로 자동 등록을 확인합니다.
3. 회사 정책을 확인한 뒤 테스트 주소로 Gmail 요약 알림을 확인합니다.
4. 마지막에 OpenAI를 켜고 한글·영문 가짜 메일 분석을 확인합니다.

## 보안 확인

```powershell
git status --short
git check-ignore .env
git check-ignore attachments\sample.pdf
git check-ignore logs\assistant.log
```

`.env`, 실제 이메일 주소, 첨부파일, 로그, 결과물이 커밋 대상에 없어야 합니다.
