# 나만의 용돈 기입장 (`budget_app`)

- **실행 환경**: Python 3.10 이상 (추가 설치 없이 기본 기능만 사용)
- **실행 방법**: `python -m budget_app <명령> [옵션]` (모든 명령 `-help` 지원)
- **테스트 실행**: `python -m unittest discover -s tests -v`

## 과제 소개
외부 프로그램 설치 없이 Python 기본 기능만으로 만든 **터미널 용돈 기입장(가계부)**입니다.
수입·지출을 **추가·조회·검색·수정·삭제**할 수 있고, **한 달 요약, 예산 초과 경고, 카테고리 관리, CSV 파일 가져오기/내보내기**까지 10가지 기능을 모두 지원합니다.
프로그램을 꺼도 기록이 남도록 파일 3개로 나눠 저장하며, 중간에 오류가 나도 기록이 깨지지 않게 안전장치를 넣었습니다.

- **CLI(터미널 프로그램)**: 마우스 대신 **명령어를 입력해 실행하는 프로그램**
- **JSONL**: 거래 1건을 **한 줄씩 저장하는 텍스트 파일 형식**
- **CSV**: 엑셀에서도 바로 열 수 있는 **쉼표로 구분된 표 파일**

---

## 핵심 개념 정리 (과제 목표 Q&A)

**Q1. 파일 저장과 보너스(원자적 저장)는 어떻게 동작하나요?**
- 💡 **쉽게 말해**: **거래장·항목표·예산표 공책 3권**에 나눠 적고, 내용을 고칠 때는 **연습장에 먼저 다 쓴 뒤 완벽할 때만 본 공책과 바꿔치기**합니다.
- `./data/` 폴더에 JSONL 파일 3개로 영구 저장하며, `os.replace()`로 교체해 쓰다가 멈춰도 기존 기록이 안전하게 남습니다 ([`storage.py`](budget_app/storage.py#L15-L29), [`L54-L82`](budget_app/storage.py#L54-L82)).

![3개 파일 저장과 원자적 교체 구조](images/storage-atomic.svg)

**Q2. 왜 파일과 클래스를 4계층으로 나눴나요?**
- 💡 **쉽게 말해**: **식당의 역할 분담**과 같습니다. 한 사람이 다 하면 헷갈리고 고치기 어렵기 때문입니다.
- `cli.py`(홀 서빙 · 입력/출력), `service.py`(주방장 · 계산/규칙), `storage.py`(창고 · 파일 저장), `models.py`(재료 검수 · 데이터 형식/검증)로 나눴습니다.

```mermaid
flowchart TD
    U["터미널 명령 (python -m budget_app ...)"] --> D["@handle_errors 데코레이터 (입구 안전요원 · 예외 처리)"]
    D --> CLI["cli.py (홀 서빙 · 옵션 파싱 · 입출력)"]
    CLI --> SVC["service.py (주방장 · 계산 · 규칙)"]
    CLI --> EXC["exchange.py (CSV 가져오기 · 내보내기)"]
    SVC --> MOD["models.py (재료 검수 · 데이터 구조 · 검증)"]
    SVC --> STO["storage.py (창고 관리 · 임시파일 + os.replace)"]
    STO --> F1["transactions.jsonl"]
    STO --> F2["categories.jsonl"]
    STO --> F3["budgets.jsonl"]
```

**Q3. `yield` 제너레이터로 스트리밍 처리한 이유는?**
- 💡 **쉽게 말해**: **1,000쪽짜리 책을 한 번에 다 외우지 않고, 필요한 만큼 한 쪽씩 넘겨 읽는 것**과 같습니다.
- 거래가 많아져도 메모리를 아끼기 위해 `yield`로 한 줄씩 읽고, 최신순 저장이라 `list -limit 5`는 앞에서 **딱 5줄만 읽고 끝납니다** ([`service.py`](budget_app/service.py#L35-L45)).

```mermaid
flowchart LR
    F["transactions.jsonl (최신순 저장)"] -- "한 줄씩 yield" --> R["read_records"]
    R -- "한 건씩 yield" --> I["iter_transactions"]
    I -- "조건 일치만 yield" --> S["search / list -limit 5 (5건만 읽고 종료)"]
```

**Q4. 데코레이터와 Q5. 타입 힌트는 왜 썼나요?**
- 💡 **데코레이터 = 매장 입구 안내원 한 명**: 명령마다 오류 처리 코드를 복붙하지 않고 `@handle_errors` 한곳으로 모아, 오류 시 어려운 에러 로그 대신 `[오류]` + `[힌트]`만 깔끔하게 보여줍니다 ([`cli.py`](budget_app/cli.py#L24-L39)).
- 💡 **타입 힌트 = 택배 상자 겉면 스티커**: `summarize(month: str, top: int) -> Summary`처럼 "문자열·정수를 받아 요약 결과를 돌려준다"고 미리 적어둬서 실수를 줄입니다 ([`service.py`](budget_app/service.py#L101)).

![데코레이터와 타입 힌트 구조](images/decorator-typing.svg)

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
