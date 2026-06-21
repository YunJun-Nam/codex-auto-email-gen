# Outlook AI 업무 비서

Windows Desktop Outlook의 지정 업무 계정에서 신규 메일을 확인하고, 한글·영문 메일을 업무 단위로 분석하는 Python 프로그램입니다. 분석 결과는 Tkinter 화면에 표시되며, 사용자가 로컬 설정에서 허용하면 Notion 자동 등록과 Outlook 기반 Gmail 요약 알림을 수행합니다.

## 자동 처리 흐름

```text
지정 업무 계정의 신규 메일 감지
→ 첨부파일 요약
→ 규칙 기반 또는 OpenAI 업무 분석
→ UI 메일 카드 표시
→ Notion 중복 확인 및 자동 등록
→ Outlook을 통한 Gmail 요약 알림
```

자동화 기능은 기본적으로 꺼져 있습니다. `.env`의 플래그를 `true`로 설정한 기능만 실행됩니다.

## 현재 지원 기능

- Outlook에 등록된 계정 조회와 지정 업무 계정 Inbox 폴링
- 한글·영문 신규 메일 제목, 발신자, 수신 시간, 본문 추출
- PDF, Excel, PowerPoint 텍스트 추출과 이미지 기본 정보 확인
- KCC 업무 기준의 규칙 기반 분류·우선순위·오늘 할 일·주간 리스크
- OpenAI Responses API Structured Outputs 기반 한국어 분석
- Tkinter 메일 카드와 Notion/Gmail 자동 처리 상태 표시
- 메일 ID를 이용한 Notion 중복 등록 방지
- 지정 Outlook 계정을 이용한 Gmail 요약 알림
- 민감한 원문을 남기지 않는 회전 로그

## 1. 준비 사항

- Windows
- Python 3.9 이상
- VSCode
- COM 접근이 가능한 Windows Desktop Outlook
- Outlook에 등록된 업무용 발신 계정

## 2. 설치

VSCode에서 프로젝트 폴더를 열고 PowerShell 터미널에서 실행합니다.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

PowerShell이 가상환경 실행을 막으면 현재 터미널에만 다음 설정을 적용합니다.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. 환경설정

```powershell
Copy-Item .env.example .env
```

실제 이메일 주소, Key, Token은 로컬 `.env`에만 입력합니다.

```dotenv
WORK_EMAIL_ACCOUNT=your-work-account@example.com
ALERT_EMAIL_TO=your-alert-address@example.com

ENABLE_AUTO_NOTION=false
ENABLE_EMAIL_ALERT=false
```

`WORK_EMAIL_ACCOUNT`는 필수입니다. 이 값이 없으면 모든 계정을 감시하지 않고 프로그램 시작을 중단합니다.

| 항목 | 기본값 | 설명 |
|---|---|---|
| `WORK_EMAIL_ACCOUNT` | 비어 있음 | 감시 및 Gmail 알림 발신에 사용할 Outlook 계정 |
| `ALERT_EMAIL_TO` | 비어 있음 | 요약 알림 수신 이메일 |
| `ENABLE_AUTO_NOTION` | `false` | Notion 자동 등록 허용 |
| `ENABLE_EMAIL_ALERT` | `false` | Outlook 기반 Gmail 알림 허용 |
| `USE_OPENAI` | `false` | OpenAI 분석 사용 여부 |
| `OPENAI_API_KEY` | 비어 있음 | OpenAI 사용 시 필요한 Key |
| `OPENAI_MODEL` | `gpt-5.5` | 업무 분석 모델 |
| `NOTION_TOKEN` | 비어 있음 | Notion 자동 등록 Token |
| `NOTION_DATA_SOURCE_ID` | 비어 있음 | 현재 Notion API의 Data Source ID |
| `NOTION_DATABASE_ID` | 비어 있음 | 이전 설정 호환용 fallback |
| `ATTACHMENT_SAVE_DIR` | `attachments` | 첨부파일 임시 저장 위치 |
| `LOG_DIR` | `logs` | 실행 로그 위치 |
| `WATCH_INTERVAL_SEC` | `15` | Outlook 확인 주기 |
| `MAX_ATTACHMENT_SIZE_MB` | `20` | 첨부파일 최대 크기 |

### 안전한 첫 실행

처음에는 다음처럼 외부 동작을 모두 끄고 규칙 분석과 업무 계정 필터만 확인합니다.

```dotenv
USE_OPENAI=false
ENABLE_AUTO_NOTION=false
ENABLE_EMAIL_ALERT=false
```

이때도 `WORK_EMAIL_ACCOUNT`에는 테스트할 Outlook 업무 계정을 입력해야 합니다.

그다음 Notion과 이메일 알림을 한 기능씩 켜서 별도 테스트 자료로 확인합니다.

## 4. Notion 준비

Notion API의 현재 페이지 생성 단위는 Data Source입니다. [Notion DB 설계 문서](docs/NOTION_SCHEMA.md)에 맞는 속성을 만든 뒤 `NOTION_DATA_SOURCE_ID`를 설정합니다.

## 5. 실행

Outlook Desktop을 먼저 실행하고 다음 명령을 사용합니다.

```powershell
python -m app.main
```

지정한 업무 계정을 찾지 못하면 다른 기본 계정을 대신 감시하거나 발신하지 않습니다.

## 6. 테스트

자동 테스트는 실제 Outlook, OpenAI, Notion, Gmail에 연결하지 않습니다.

```powershell
python -m unittest discover -s tests -v
```

## 보안 주의사항

- 실제 업무·개인 이메일 주소를 `.env.example`이나 코드에 넣지 마세요.
- 회사 메일 요약을 외부 Gmail로 보내기 전에 회사 보안 정책과 승인을 확인하세요.
- Gmail 알림에는 원본 메일 본문과 첨부파일을 포함하지 않습니다.
- 실제 메일, 첨부파일, 로그, 분석 결과, `.env`는 Git에 추가하지 마세요.
- 지정 업무 계정을 찾지 못하면 기본 Outlook 계정으로 우회 발송하지 않습니다.

## MVP 제한사항

- 처리한 메일 ID는 메모리에만 보관하므로 프로그램 재시작 시 초기화됩니다.
- Notion의 기존 `메일ID`가 확인되면 Notion과 Gmail 중복 처리를 생략합니다.
- Outlook 실시간 이벤트 대신 안정적인 주기 확인 방식을 사용합니다.
- 이미지는 OCR이나 Vision 분석 없이 파일 정보만 표시합니다.
- 임시 첨부파일 자동 삭제와 일일 업무 브리핑은 아직 구현되지 않았습니다.
- 실제 회사 환경의 Outlook/OpenAI/Notion/Gmail 연결은 별도 수동 검증이 필요합니다.
