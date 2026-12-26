# 나만의 용돈 기입장 (`budget_app`)

- **실행 환경**: Python 3.10 이상 (표준 라이브러리만 사용)
- **실행 방법**: `python -m budget_app <명령> [옵션]` (모든 명령 `-help` 지원)
- **테스트 실행**: `python -m unittest discover -s tests -v`

## 과제 소개
Python 표준 라이브러리만으로 만든 **파일 기반 콘솔 가계부 프로그램**입니다.
터미널에서 **거래 추가·목록·검색·수정·삭제, 월별 요약, 예산 초과 경고, 카테고리 관리, CSV 가져오기/내보내기**까지 총 10가지 기능을 사용할 수 있습니다.
데이터는 `./data/` 폴더의 JSONL 파일 3개(`transactions`, `categories`, `budgets`)에 영구 저장되며, **제너레이터 스트리밍, 데코레이터 예외 처리, 타입 힌트, 4계층 모듈 분리**와 보너스 **저장 원자성 강화**까지 적용했습니다.

---

## 한눈에 보는 프로그램 구조

### 1) 4계층 모듈 구조 & 안전한 파일 저장
```mermaid
flowchart TD
    U["터미널 명령 (python -m budget_app ...)"] --> D["@handle_errors 데코레이터 (공통 예외 처리)"]
    D --> CLI["cli.py (옵션 파싱 · 입출력)"]
    CLI --> SVC["service.py (BudgetService · 계산 · 규칙)"]
    CLI --> EXC["exchange.py (CSV 가져오기 · 내보내기)"]
    SVC --> MOD["models.py (Transaction · 입력 검증)"]
    SVC --> STO["storage.py (LedgerStore · 임시파일 + os.replace)"]
    STO --> F1["transactions.jsonl"]
    STO --> F2["categories.jsonl"]
    STO --> F3["budgets.jsonl"]
```

### 2) `yield` 제너레이터 스트리밍 흐름
```mermaid
flowchart LR
    F["transactions.jsonl (최신순 저장)"] -- "한 줄씩 yield" --> R["read_records"]
    R -- "한 건씩 yield" --> I["iter_transactions"]
    I -- "조건 일치만 yield" --> S["search / list -limit 5 (5건만 읽고 종료)"]
```

---

## 핵심 개념 한눈에 알아보기 (과제 목표 Q&A)

**Q1. 파일 저장과 10가지 기능은 어떻게 구현했나요?**
- `data/` 폴더에 `transactions.jsonl`·`categories.jsonl`·`budgets.jsonl` 3개 파일로 나눠 저장하고, CRUD·검색·요약·예산·카테고리·CSV 입출력을 모두 구현했습니다 ([`storage.py`](budget_app/storage.py#L54-L82)).

**Q2. 클래스와 모듈 4계층은 각각 무슨 역할을 하나요?**
- 위 구조도처럼 `models.py`(데이터 구조·검증), `storage.py`(JSONL 파일 저장), `service.py`(계산·업무 규칙), `cli.py`(명령 파싱·입출력)로 책임을 나눠 유지보수하기 쉽게 설계했습니다.

**Q3. `yield` 제너레이터로 스트리밍 처리한 이유는?**
- 파일이 커져도 전체를 메모리에 올리지 않고 한 줄씩 처리하기 위해서입니다. 최신순 저장이라 `list -limit 5`도 앞에서 5줄만 읽고 끝납니다 ([`service.py`](budget_app/service.py#L35-L45)).

**Q4. 데코레이터로 무엇을 왜 분리했나요?**
- 명령마다 `try/except`를 중복하지 않으려고 `@handle_errors` 한곳으로 오류 처리를 모았습니다. 오류 시 스택트레이스 대신 `[오류]` + `[힌트]`를 출력하고 종료 코드 `1`로 끝납니다 ([`cli.py`](budget_app/cli.py#L24-L39)).

**Q5. 타입 힌트의 이점과 코드 예시는?**
- `def summarize(self, month: str, top: int) -> Summary:`처럼 함수의 입출력 타입을 첫 줄만 보고 바로 알 수 있고, 실행 전에 타입 실수를 잡을 수 있습니다 ([`service.py`](budget_app/service.py#L101)).

- **보너스 (저장 원자성 강화)**: 수정·삭제 시 임시 파일에 먼저 다 쓴 뒤 `os.replace()`로 교체해 중간 오류가 나도 원본 데이터가 깨지지 않습니다 ([`storage.py`](budget_app/storage.py#L15-L29)).

---

## 주요 명령어 예시 (`update`는 옵션 방식 고정)

```bat
python -m budget_app add
python -m budget_app list -limit 5
python -m budget_app search -from 2024-01-01 -to 2024-01-31 -category food -type expense -q 점심 -tag 학교
python -m budget_app budget set -month 2024-01 -amount 10000
python -m budget_app summary -month 2024-01 -top 3
python -m budget_app category add -name 간식
python -m budget_app category list
python -m budget_app category remove -name 간식
python -m budget_app update -id TX-실제ID -amount 12000
python -m budget_app delete -id TX-실제ID
python -m budget_app import -from input.csv
python -m budget_app export -out result.csv -month 2024-01
```
- 저장 폴더 변경: `-data-dir 경로` / `export`는 `-month` 또는 `-from`·`-to` 필수.

---

## Import / Export CSV 스키마 (UTF-8, 헤더 포함)

| column | required | 설명 |
| --- | --- | --- |
| `date` | Y | `YYYY-MM-DD` |
| `type` | Y | `income` 또는 `expense` |
| `category` | Y | 등록된 카테고리 |
| `amount` | Y | 양의 정수 |
| `memo` | N | 문자열 |
| `tags` | N | 쉼표(`,`) 구분 문자열 |

```csv
date,type,category,amount,memo,tags
2024-01-15,expense,food,15000,점심,"식사,학교"
```
