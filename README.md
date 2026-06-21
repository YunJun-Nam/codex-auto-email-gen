# Outlook AI 업무 비서

Windows Desktop Outlook의 신규 메일을 일정 간격으로 확인하고, 업무 분석 결과를 Tkinter 화면에 보여 주는 Python MVP입니다. 기본값은 외부 API를 사용하지 않는 규칙 기반 분석이며, 사용자가 설정하면 OpenAI 분석과 Notion 업무 등록을 사용할 수 있습니다.

## 현재 지원 기능

- Outlook에 등록된 여러 계정의 Inbox 폴링
- 신규 메일 제목, 발신자, 수신 시간, 본문, 첨부파일 목록 추출
- PDF, Excel, PowerPoint 텍스트 추출과 이미지 기본 정보 확인
- 규칙 기반 업무 분류 및 우선순위 분석
- OpenAI Responses API Structured Outputs 기반 분석
- Tkinter 메일 카드와 사용자가 누르는 Notion 등록 버튼
- 민감한 원문을 남기지 않는 회전 로그

## 1. 준비 사항

- Windows
- Python 3.9 이상
- VSCode
- COM 접근이 가능한 Windows Desktop Outlook과 등록된 메일 계정

## 2. 설치

VSCode에서 이 프로젝트 폴더를 열고 PowerShell 터미널에서 실행합니다.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

PowerShell이 가상환경 실행을 막으면 현재 터미널에만 다음 설정을 적용한 뒤 다시 활성화합니다.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. 환경설정

```powershell
Copy-Item .env.example .env
```

`.env`에서 필요한 항목만 수정합니다. 실제 값이 들어간 `.env`는 Git에 올리지 않습니다.

| 항목 | 기본값 | 설명 |
|---|---|---|
| `USE_OPENAI` | `false` | `true`일 때만 OpenAI 분석 사용 |
| `OPENAI_API_KEY` | 비어 있음 | OpenAI 사용 시 필요한 Key |
| `OPENAI_MODEL` | `gpt-5.5` | 업무 분석 모델 |
| `NOTION_TOKEN` | 비어 있음 | Notion 등록 시 필요한 Token |
| `NOTION_DATABASE_ID` | 비어 있음 | 업무 DB ID |
| `ATTACHMENT_SAVE_DIR` | `attachments` | 첨부파일 임시 저장 위치 |
| `LOG_DIR` | `logs` | 실행 로그 위치 |
| `WATCH_INTERVAL_SEC` | `15` | Outlook 확인 주기 |
| `MAX_ATTACHMENT_SIZE_MB` | `20` | 첨부파일 최대 크기 |

규칙 기반 분석만 사용할 때는 Key와 Token을 입력하지 않아도 됩니다. Notion 버튼을 사용하려면 [Notion DB 속성 문서](docs/NOTION_SCHEMA.md)에 맞게 데이터베이스를 준비해야 합니다.

## 4. 실행

Outlook Desktop을 먼저 실행하고 다음 명령을 사용합니다.

```powershell
python -m app.main
```

프로그램은 최근 10분 이내 메일을 확인합니다. 메일을 삭제하거나 이동하지 않으며, Notion 등록은 사용자가 카드의 버튼을 눌렀을 때만 실행됩니다.

## 5. 테스트

테스트는 실제 Outlook, OpenAI, Notion에 연결하지 않습니다.

```powershell
python -m unittest discover -s tests -v
```

## 보안 주의사항

- 실제 메일, 첨부파일, 로그, 분석 결과를 Git에 추가하지 마세요.
- 오류를 공유할 때도 Key, Token, 메일 주소와 본문을 제거하세요.
- `attachments/`, `logs/`, `output/`의 실제 파일은 `.gitignore`로 제외됩니다.

## MVP 제한사항

- 처리한 메일 ID는 메모리에만 보관하므로 프로그램을 다시 시작하면 초기화됩니다.
- Outlook 실시간 이벤트 대신 안정적인 주기 확인 방식을 사용합니다.
- 이미지는 OCR이나 Vision 분석 없이 파일 정보만 표시합니다.
- 일일 업무 브리핑 파일 생성은 아직 구현되지 않았습니다.
- 실제 회사 환경의 Outlook/OpenAI/Notion 연결은 별도 검증이 필요합니다.
