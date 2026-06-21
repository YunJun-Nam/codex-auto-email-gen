# 테스트 계획

## 공통 원칙

- 실제 회사 메일과 첨부파일을 사용하지 않습니다.
- 단위 테스트에서 Outlook, OpenAI, Notion 네트워크를 호출하지 않습니다.
- 테스트 값에는 `.test` 이메일 주소와 가짜 ID만 사용합니다.

## 자동 테스트

```powershell
python -m unittest discover -s tests -v
```

| 모듈 | 확인 항목 |
|---|---|
| config | 안전한 기본값, Key 누락, 잘못된 정수 |
| models | JSON 결과 변환과 필수 필드 |
| outlook_watcher | 메일 추출, 안전한 파일명, 중복 ID |
| attachment_reader | 누락 파일, 미지원 형식, 형식별 읽기 |
| ai_analyzer | 키워드 분류, 날짜, 정상/오류 JSON, fallback |
| notion_writer | 속성 매핑, 성공, 설정 누락 |
| ui | Queue 카드 추가와 등록 상태 |
| main | 가짜 모듈로 전체 처리 순서 |

## 수동 테스트

### Outlook

1. 별도 테스트 계정을 Outlook에 등록합니다.
2. 개인정보 없는 테스트 메일을 보냅니다.
3. 메일이 이동·삭제·읽음 처리되지 않는지 확인합니다.
4. 여러 계정에서 한 번씩 감지되는지 확인합니다.

### OpenAI

1. 테스트용 Key를 로컬 `.env`에만 넣습니다.
2. `USE_OPENAI=true`로 설정합니다.
3. 가짜 업무 메일이 정해진 JSON 구조로 표시되는지 확인합니다.
4. 네트워크 차단 시 규칙 기반 분석으로 대체되는지 확인합니다.

### Notion

1. 별도 테스트 DB를 준비합니다.
2. 사용자가 버튼을 누르기 전 페이지가 생성되지 않는지 확인합니다.
3. 성공과 속성명 오류가 UI 상태로 표시되는지 확인합니다.

## 보안 확인

```powershell
git status --short
git check-ignore .env
```

실제 `.env`, 로그, 첨부파일, 결과물이 Git 상태에 보이면 커밋 전에 제외합니다.
