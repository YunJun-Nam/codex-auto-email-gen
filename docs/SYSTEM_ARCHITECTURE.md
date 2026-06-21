# 시스템 아키텍처

## 목표

Windows Desktop Outlook의 신규 메일을 안전하게 읽고, 첨부파일과 메일 본문을 업무 정보로 분석한 뒤 사용자가 확인할 수 있게 합니다. 사용자가 선택한 항목만 Notion 업무 DB에 등록합니다.

외부 API는 OpenAI API와 Notion API만 사용합니다. Outlook은 Windows 로컬 COM 연결을 사용합니다.

## 전체 흐름

```mermaid
flowchart LR
    A["Outlook Desktop<br/>모든 계정 Inbox"] --> B["OutlookWatcher<br/>주기적 신규 메일 확인"]
    B --> C["MailItem<br/>공통 메일 데이터"]
    C --> D["AttachmentReader<br/>PDF·Excel·PPT·이미지"]
    C --> E["BaseAnalyzer"]
    D --> E
    E --> F["AnalysisResult"]
    F --> G["Tkinter UI<br/>메일 카드"]
    G -->|"사용자 선택"| H["NotionWriter"]
    H --> I["Notion 업무 DB"]
```

## 모듈 책임

| 모듈 | 입력 | 출력 | 외부 의존성 |
|---|---|---|---|
| `config.py` | `.env`, 환경 변수 | `AppConfig` | python-dotenv |
| `outlook_watcher.py` | Outlook COM 메시지 | `MailItem` | pywin32 |
| `attachment_reader.py` | 임시 첨부파일 경로 | 텍스트 요약 | PyMuPDF, openpyxl, python-pptx, pillow |
| `ai_analyzer.py` | `MailItem`, 첨부 요약 | `AnalysisResult` | 선택적으로 OpenAI API |
| `ui.py` | `MailItem`, `AnalysisResult` | 사용자 등록 요청 | Tkinter |
| `notion_writer.py` | 메일, 분석 결과 | 성공 여부와 메시지 | 선택적으로 Notion API |
| `logger.py` | 상태와 안전한 오류 정보 | 콘솔·회전 로그 | Python logging |
| `main.py` | 모든 모듈 | 전체 실행 흐름 | 직접 기능 구현 없음 |

## 신규 메일 처리 순서

1. `OutlookWatcher`가 등록된 Store의 Inbox를 순서대로 확인합니다.
2. 최근 메일 중 메모리의 처리 ID 집합에 없는 메일만 선택합니다.
3. 메일과 첨부파일 정보를 `MailItem`, `AttachmentInfo`로 변환합니다.
4. 지원 첨부파일을 임시 폴더에 저장하고 텍스트를 추출합니다.
5. 설정에 따라 `RuleBasedAnalyzer` 또는 `OpenAIAnalyzer`를 호출합니다.
6. OpenAI 실패 시 규칙 기반 분석으로 대체합니다.
7. 분석 결과를 스레드 안전한 Queue로 Tkinter UI에 전달합니다.
8. 사용자가 Notion 버튼을 누르면 `NotionWriter`가 페이지를 생성합니다.

## 스레드 구조

- 메인 스레드: Tkinter 이벤트 루프
- Outlook 감시 스레드: COM 초기화, 폴링, 메일 처리
- Notion 등록 스레드: UI가 멈추지 않도록 등록 요청 수행
- UI 변경: Queue를 통해 메인 스레드에서만 실행

## 실패 격리

- 한 계정의 조회 실패가 다른 계정 확인을 중단하지 않습니다.
- 한 메일의 분석 실패가 Outlook 감시 루프를 종료하지 않습니다.
- 첨부파일 읽기 실패는 안전한 요약 메시지로 변환됩니다.
- OpenAI 실패는 규칙 기반 분석으로 대체됩니다.
- Notion 실패는 UI 상태 메시지로 표시됩니다.

## 개인정보 원칙

- 메일 원문은 기본적으로 메모리에서 처리합니다.
- 실제 첨부파일, 로그, 결과 폴더는 Git에서 제외합니다.
- 로그에는 메일 본문, 이메일 주소, Key, Token을 기록하지 않습니다.
- Notion 등록은 반드시 사용자 버튼 입력 후 실행합니다.
