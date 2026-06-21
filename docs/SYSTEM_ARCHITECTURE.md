# 시스템 아키텍처

## 목표

Windows Desktop Outlook의 지정 업무 계정에서 신규 메일을 읽고, 한글·영문 제목과 본문을 업무 정보로 정리합니다. 분석 결과는 UI에 먼저 표시한 뒤 설정에 따라 Notion 자동 등록과 Outlook 기반 Gmail 요약 알림을 수행합니다.

외부 API는 OpenAI API와 Notion API만 사용합니다. Outlook 감시와 Gmail 알림 발송은 Windows 로컬 Outlook COM을 사용합니다.

## 전체 흐름

```mermaid
flowchart LR
    A["Outlook Desktop<br/>등록된 모든 계정 조회"] --> B["WORK_EMAIL_ACCOUNT<br/>업무 계정 필터"]
    B --> C["OutlookWatcher<br/>주기적 신규 메일 확인"]
    C --> D["MailItem<br/>공통 메일 데이터"]
    D --> E["AttachmentReader<br/>PDF·Excel·PPT·이미지"]
    D --> F["BaseAnalyzer"]
    E --> F
    F --> G["AnalysisResult<br/>한국어 업무 분석"]
    G --> H["Tkinter UI<br/>메일 카드·처리 상태"]
    H --> I["NotionWriter<br/>메일ID 중복 조회"]
    I --> J["Notion Data Source"]
    I --> K["AlertSender<br/>요약 알림 작성"]
    K --> L["지정 Outlook 계정"]
    L --> M["Gmail 알림 주소"]
```

## 모듈 책임

| 모듈 | 입력 | 출력 | 외부 의존성 |
|---|---|---|---|
| `config.py` | `.env`, 환경 변수 | `AppConfig` | python-dotenv |
| `models.py` | 모듈 데이터 | 공통 dataclass | 없음 |
| `outlook_watcher.py` | Outlook 계정·메시지 | `MailItem` | pywin32 |
| `attachment_reader.py` | 임시 첨부파일 | 텍스트 요약 | 문서별 라이브러리 |
| `ai_analyzer.py` | 메일·첨부 요약 | `AnalysisResult` | 선택적으로 OpenAI |
| `ui.py` | 분석·처리 상태 | 화면 카드 | Tkinter |
| `notion_writer.py` | 메일·분석 | `OperationResult` | 선택적으로 Notion |
| `alert_sender.py` | 분석·Notion 결과 | `OperationResult` | Outlook COM |
| `main.py` | 모든 모듈 | 전체 자동 처리 순서 | 직접 기능 구현 없음 |

## 신규 메일 처리 순서

1. Outlook의 모든 계정을 조회합니다.
2. SMTP 주소 또는 표시 이름이 `WORK_EMAIL_ACCOUNT`와 정확히 같은 Inbox만 선택합니다.
3. 최근 메일 중 메모리의 처리 ID 집합에 없는 메일을 `MailItem`으로 변환합니다.
4. 지원 첨부파일을 임시 저장하고 텍스트 요약을 만듭니다.
5. OpenAI 또는 규칙 기반 분석기로 한국어 `AnalysisResult`를 만듭니다.
6. UI에 메일 카드와 “처리 중” 상태를 먼저 표시합니다.
7. `ENABLE_AUTO_NOTION=true`이면 `메일ID` 중복 조회 후 Notion에 등록합니다.
8. 중복 메일이 아니고 `ENABLE_EMAIL_ALERT=true`이면 Gmail 요약 알림을 발송합니다.
9. UI의 Notion/Gmail 상태를 완료·생략·실패로 갱신합니다.

## 실패 격리

- 업무 계정을 찾지 못하면 다른 계정을 대신 감시하거나 발신하지 않습니다.
- 첨부파일 요약 실패가 메일 본문 분석을 막지 않습니다.
- OpenAI 실패는 규칙 기반 분석으로 대체합니다.
- Notion 실패 후에도 실패 상태를 포함한 Gmail 요약 알림을 시도할 수 있습니다.
- 메일 하나의 실패가 Outlook 감시 루프를 종료하지 않습니다.

## 개인정보와 외부 전송

- 실제 이메일 주소, Key, Token은 로컬 `.env`에서만 관리합니다.
- OpenAI에는 발신자 주소와 수신 시간을 보내지 않습니다.
- Gmail 알림에는 원본 본문과 첨부파일을 포함하지 않습니다.
- 외부 Gmail 전송은 회사 보안 정책을 확인한 뒤 명시적으로 활성화합니다.
