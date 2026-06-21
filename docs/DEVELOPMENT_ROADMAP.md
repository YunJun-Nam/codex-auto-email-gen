# 개발 로드맵

각 단계는 코드, 완료 기준, 확인 방법을 함께 관리합니다.

## 1단계: 프로젝트 구조 생성

- 상태: 완료
- 완료 기준: 폴더, 모듈, 문서, Git 저장소가 존재
- 확인: `git status`, 파일 목록 확인

## 2단계: Outlook 신규 메일 감시

- 상태: MVP 코드 작성, 실제 Outlook 환경 검증 필요
- 목표: 모든 계정 Inbox 폴링, 중복 방지, 첨부 목록 저장
- 완료 기준: 가짜 Outlook 테스트와 실제 테스트 계정 확인
- 확인: `python -m unittest tests.test_outlook_watcher -v`

## 3단계: 메일 본문 추출 및 정리

- 상태: 기본 텍스트 본문 추출 완료, HTML 정리 미구현
- 완료 기준: 텍스트/HTML 본문 정리와 길이 제한 테스트
- 확인: 가짜 본문 단위 테스트

## 4단계: OpenAI 업무 분석

- 상태: 규칙 기반 및 Structured Outputs 코드 작성, 실제 API 검증 필요
- 완료 기준: 정상 JSON, 오류 JSON, API 실패 대체 동작
- 확인: `python -m unittest tests.test_ai_analyzer -v`

## 5단계: Tkinter UI

- 상태: 목록형 메일 카드 MVP 작성, 수동 화면 검증 필요
- 완료 기준: 카드 표시, Queue 갱신, Notion 버튼 상태 확인
- 확인: 가짜 메일을 넣는 수동 UI 테스트

## 6단계: Notion 등록

- 상태: 속성 매핑과 페이지 생성 코드 작성, 실제 DB 검증 필요
- 완료 기준: 가짜 client 테스트와 실제 테스트 DB 페이지 생성
- 확인: `python -m unittest tests.test_notion_writer -v`

## 7단계: 첨부파일 분석

- 상태: PDF, Excel, PPT, 이미지 정보 코드 작성
- 완료 기준: 형식별 가짜 문서, 크기 제한, 읽기 실패 테스트
- 확인: `python -m unittest tests.test_attachment_reader -v`

## 8단계: 일일 업무 브리핑

- 상태: 미구현
- 목표: 오늘 할 일과 이번 주 리스크를 사용자 검토용으로 집계
- 완료 기준: 가짜 분석 결과 집계 테스트와 저장 정책 확정

## 9단계: 오류 처리, 로그, 테스트 보완

- 상태: 기본 실패 격리와 단위 테스트 작성, 운영 검증 필요
- 완료 기준: 민감 정보 로그 제외, 종료 처리, 전체 회귀 테스트
- 확인: `python -m unittest discover -s tests -v`
