# 내부 API 명세

## 공통 모델

### `AttachmentInfo`

| 필드 | 형식 | 설명 |
|---|---|---|
| `file_name` | `str` | 안전하게 정리한 파일명 |
| `file_path` | `str` | 임시 저장 경로 |
| `size_bytes` | `int` | 파일 크기 |
| `file_type` | `str` | 소문자 확장자 |
| `summary` | `str` | 추출된 요약 |
| `error` | `Optional[str]` | 안전한 실패 메시지 |

### `MailItem`

`mail_id`, `subject`, `sender`, `received_at`, `body`, `account_name`, `attachments`를 가집니다.

### `AnalysisResult`

`summary`, `priority`, `category`, `today_tasks`, `weekly_risks`, `recommended_actions`, `due_date`, `notion_task_name`을 가집니다.

## Config

```python
load_config(env_path: Optional[str] = None, load_env: bool = True) -> AppConfig
```

- OpenAI 사용이 켜졌는데 Key가 없으면 `ConfigurationError`
- 감시 주기 또는 파일 크기가 잘못되면 `ConfigurationError`
- 실제 비밀값은 오류 메시지에 포함하지 않음

## OutlookWatcher

```python
get_accounts(namespace=None) -> list[tuple[str, object]]
fetch_recent_mails(namespace=None) -> list[MailItem]
extract_mail_item(outlook_message, account_name="") -> MailItem
save_attachments(outlook_message) -> list[AttachmentInfo]
start_watch(callback) -> None
stop() -> None
```

`namespace`와 Outlook 메시지는 테스트 객체로 교체할 수 있습니다.

## AttachmentReader

```python
read_attachment(file_path: str, max_size_mb: int = 20) -> str
read_pdf(file_path: str) -> str
read_excel(file_path: str) -> str
read_pptx(file_path: str) -> str
read_image(file_path: str) -> str
```

읽기 실패는 예외 대신 “첨부파일 분석 실패” 메시지로 반환합니다.

## Analyzer

```python
BaseAnalyzer.analyze(mail_item, attachment_summary="") -> AnalysisResult
RuleBasedAnalyzer.analyze(mail_item, attachment_summary="") -> AnalysisResult
OpenAIAnalyzer.analyze(mail_item, attachment_summary="") -> AnalysisResult
```

`OpenAIAnalyzer`는 OpenAI Responses API의 JSON Schema Structured Outputs를 사용합니다. client를 생성자에 주입할 수 있어 네트워크 없이 테스트할 수 있습니다.

## NotionWriter

```python
build_properties(mail_item, analysis_result) -> dict
create_task(mail_item, analysis_result) -> tuple[bool, str]
```

Notion client를 생성자에 주입할 수 있습니다. 실패 메시지에는 Token이나 API 응답 원문을 포함하지 않습니다.

## UI

```python
WorkAssistantUI(on_register_notion, on_close=None, root=None)
add_mail_card(mail_item, analysis_result) -> None
set_status(message: str) -> None
run() -> None
```

백그라운드 스레드의 데이터는 Queue를 거쳐 Tkinter 메인 스레드에서 화면에 반영됩니다.
