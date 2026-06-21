# 내부 API 명세

## 공통 결과

### `OperationResult`

Notion 등록과 Gmail 발송이 공통으로 사용합니다.

| 필드 | 설명 |
|---|---|
| `success` | 작업 성공 여부 |
| `message` | UI에 표시할 한국어 상태 |
| `reference_id` | Notion 페이지 ID 등 선택 값 |
| `skipped` | 비활성화 또는 중복으로 생략했는지 여부 |

### `MailProcessingStatus`

`mail_id`, `notion_result`, `alert_result`를 묶어 UI 상태를 갱신합니다.

### `AlertMessage`

`subject`, `body`, `recipient`만 가집니다. 원본 본문과 첨부파일은 포함하지 않습니다.

## Config

```python
load_config(env_path=None, load_env=True) -> AppConfig
```

주요 자동화 필드:

- `work_email_account`
- `alert_email_to`
- `enable_auto_notion`
- `enable_email_alert`
- `notion_data_source_id`

활성화된 기능의 필수값이 없으면 시작 전에 `ConfigurationError`를 반환합니다.

## OutlookWatcher

```python
get_accounts(namespace=None) -> list[tuple[str, object]]
get_watch_accounts(namespace=None) -> list[tuple[str, object]]
fetch_recent_mails(namespace=None) -> list[MailItem]
extract_mail_item(outlook_message, account_name="") -> MailItem
start_watch(callback) -> None
stop() -> None
```

`get_accounts`는 전체 계정을 반환하고 `get_watch_accounts`는 설정된 업무 계정만 반환합니다.

## Analyzer

```python
BaseAnalyzer.analyze(mail_item, attachment_summary="") -> AnalysisResult
RuleBasedAnalyzer.analyze(mail_item, attachment_summary="") -> AnalysisResult
OpenAIAnalyzer.analyze(mail_item, attachment_summary="") -> AnalysisResult
```

규칙 분석기는 한글·영문 안전, 구매, 설비, 생산, 공사, 공무 키워드를 지원합니다. OpenAI 분석기는 Responses API의 JSON Schema Structured Outputs를 사용하고 실패 시 규칙 분석기로 대체됩니다.

## NotionWriter

```python
build_properties(mail_item, analysis_result) -> dict
create_task(mail_item, analysis_result) -> OperationResult
```

현재 Notion API의 `data_sources.query`로 `메일ID` 중복을 확인한 뒤 `parent.data_source_id`로 페이지를 만듭니다.

## AlertSender

```python
AlertSender(enabled, sender_account, recipient, outlook_application=None)
build_alert_message(mail_item, analysis_result, notion_result=None) -> AlertMessage
send_alert(mail_item, analysis_result, notion_result=None) -> OperationResult
```

Outlook `Account.SmtpAddress`로 발신 계정을 찾고 `MailItem.SendUsingAccount`를 지정한 뒤 발송합니다. 일치 계정이 없으면 기본 계정으로 우회하지 않습니다.

## UI

```python
WorkAssistantUI(on_close=None, root=None)
add_mail_card(mail_item, analysis_result, processing_status) -> None
update_processing_status(processing_status) -> None
set_status(message) -> None
run() -> None
```

Notion 버튼은 없으며 자동 처리 상태만 표시합니다.
