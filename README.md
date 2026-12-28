# 나만의 용돈 기입장 (`budget_app`)

- **실행 환경**: 파이썬 3.10 이상 (추가 설치 없이 기본 라이브러리만 사용)
- **실행 위치**: **`budget_app` 폴더와 `README.md`가 같이 보이는 폴더**에서 실행합니다.
  - *(압축을 풀었을 때 폴더가 한 겹 더 있으면 한 번 더 안으로 들어가서, 폴더 주소창에 `cmd`를 입력해 여세요.)*

## 과제 소개
외부 설치 없이 파이썬 기본 기능만으로 만든 **터미널 용돈 기입장(가계부)**입니다.
수입·지출을 **추가·목록·검색·수정·삭제**할 수 있고, **월별 요약, 예산 초과 경고, 카테고리 관리, CSV 파일 입출력**까지 10가지 기능을 지원합니다.

- **터미널 프로그램(CLI)**: 마우스 대신 명령어를 쳐서 실행하는 프로그램
- **JSONL 파일**: 거래 1건을 한 줄씩 저장하는 텍스트 파일
- **CSV 파일**: 엑셀에서도 바로 열리는 쉼표 구분 표 파일

![용돈 기입장 핵심 기능과 구조 한눈에 보기](images/overview-map.svg)

---

## 핵심 개념 정리 (Q1 ~ Q5)

### Q1. 파일 영구 저장과 10가지 기능
- 프로그램을 꺼도 기록이 남도록 `data/` 폴더에 **거래 · 카테고리 · 예산 3개 파일**로 나눠 저장합니다 ([`storage.py`](budget_app/storage.py#L54-L82)).
- 처음 실행하면 저장 파일과 기본 카테고리 5개(식비 `food`, 교통 `transport`, 월세 `rent`, 급여 `salary`, 기타 `etc`)가 자동 생성되며, 한글 카테고리도 추가할 수 있습니다. 사용 중인 카테고리는 실수로 지워지지 않게 삭제를 막아줍니다.

![3개 파일 영구 저장 구조](images/q1-storage.svg)

<details>
<summary><strong>꼬리질문 대비: JSONL을 쓴 이유 · 동시 실행 방지</strong></summary>

- **일반 JSON 대신 JSONL을 쓴 이유**: 일반 JSON은 파일 전체가 하나의 큰 목록이라 한 줄씩 읽기 어렵지만, JSONL은 **한 줄 = 거래 1건**이라 대용량도 한 줄씩 읽기 좋고 태그 배열(`["식사", "학교"]`)도 그대로 저장됩니다. (한글 메모·태그도 그대로 저장)
- **동시 실행 충돌 방지**: 실행할 때 잠금 파일(`.ledger.lock`)을 걸어 두 터미널이 동시에 파일을 덮어쓰지 못하게 막습니다.

</details>

### Q2. 클래스와 모듈 4계층 분리
- **식당 역할 분담**처럼 코드를 4계층으로 나눠 한쪽을 고쳐도 다른 쪽이 꼬이지 않게 설계했습니다.
  - **입출력(`cli.py`)**: 명령어·옵션 받기, 화면 출력
  - **계산·규칙(`service.py`)**: 월별 합계·지출 순위 계산, 카테고리 규칙 검사
  - **파일 저장(`storage.py`)**: 3개 파일 읽기/쓰기, 동시 실행 잠금
  - **데이터 검수(`models.py`)**: 거래 형식 정의, 날짜·금액·타입 검증
  - **CSV 입출력(`exchange.py`)**: CSV 가져오기·내보내기

```mermaid
flowchart TD
    U["터미널 명령 입력"] --> D["공통 오류 처리 (데코레이터)"]
    D --> CLI["입출력 (cli.py)"]
    CLI --> SVC["계산 · 규칙 (service.py)"]
    CLI --> EXC["CSV 입출력 (exchange.py)"]
    SVC --> MOD["데이터 검수 (models.py)"]
    SVC --> STO["파일 저장 (storage.py)"]
    STO --> F1["거래 내역 파일"]
    STO --> F2["카테고리 파일"]
    STO --> F3["월별 예산 파일"]
```

<details>
<summary><strong>꼬리질문 대비: 실행 순서 · 불변 dataclass 이유</strong></summary>

- **명령 1번 실행 흐름**: `__main__.py`(시작) → `cli.py`(명령 해석·출력) → `service.py`(계산·규칙) → `storage.py`/`models.py`(파일 저장·값 검증) 순서로 호출됩니다.
- **`@dataclass(frozen=True)` 이유**: 거래 객체를 만드는 반복 코드를 줄여주고, `frozen=True`로 한 번 만든 거래 값이 중간에 실수로 바뀌지 않게 보호합니다.

</details>

### Q3. 제너레이터(`yield`) 스트리밍 처리
- 파일이 커져도 메모리에 한꺼번에 올리지 않고, **책을 한 쪽씩 넘겨 읽듯 한 줄씩 꺼내 처리**합니다 ([`service.py`](budget_app/service.py#L35-L45)).
- 거래를 최신순으로 저장해 두어서 최근 5건 조회(`list -limit 5`)도 앞에서 **딱 5줄만 읽고 끝납니다.**

```mermaid
flowchart LR
    F["거래 내역 파일 (최신순)"] -- "한 줄씩 읽기" --> R["파일 읽기"]
    R -- "한 건씩 검증" --> I["거래 변환"]
    I -- "조건 일치만 전달" --> S["검색 / 최근 5건 (5줄만 읽고 종료)"]
```

<details>
<summary><strong>꼬리질문 대비: yield vs return · 5줄만 읽는 원리</strong></summary>

- **`yield` vs `return`**: `return`은 결과를 리스트로 다 만들어 한꺼번에 돌려주지만, `yield`는 **1건씩 건네주고 잠시 멈췄다가** 다음 요청 때 이어서 읽습니다.
- **5줄만 읽고 끝나는 이유**: 저장할 때부터 날짜 최신순을 유지(`heapq.merge`)하므로, `list -limit 5`는 `itertools.islice`로 앞에서 5건만 꺼내고 즉시 멈춥니다. *(단, CSV 가져오기는 날짜순 정렬을 위해 새 CSV 파일만 메모리에 올립니다.)*

</details>

### Q4. 데코레이터로 공통 오류 처리 분리
- 명령어마다 오류 처리 코드를 복붙하지 않고, **공통 오류 처리 데코레이터(`@handle_errors`)** 한곳으로 모았습니다 ([`cli.py`](budget_app/cli.py#L24-L39)).
- 오류가 나도 복잡한 에러 코드 대신 **`[오류]` + `[힌트]`**만 깔끔하게 출력하고, 정상은 `0`·오류는 `1`로 종료합니다.

![데코레이터 공통 오류 처리 구조](images/q4-decorator.svg)

<details>
<summary><strong>꼬리질문 대비: 데코레이터 동작 원리 · 종료 코드</strong></summary>

- **어떻게 동작하나요?**: `main()` 함수 위에 `@handle_errors`를 붙이면, 오류 처리 함수가 `main()`을 바깥에서 감싸 대신 실행하며 `try/except`로 모든 예외를 잡아냅니다. (`@wraps`로 원래 함수 이름 유지)
- **종료 코드 기준**: 정상 종료 `0`, 입력·파일 오류 `1`, 명령어 문법 오류 `2`.

</details>

### Q5. 타입 힌트와 입출력 약속
- 함수 첫 줄에 **문자열·정수 등 입출력 종류를 미리 적어두는 기능**입니다 ([`service.py`](budget_app/service.py#L101)).
- 실행 중 값 오류는 별도 검증 함수가 잡고, 타입 힌트는 **실행 전에 편집기·검사 도구가 타입 실수를 미리 알려주어** 코드를 이해하고 관리하기 쉽게 해줍니다.

![타입 힌트 입출력 약속](images/q5-typing.svg)

<details>
<summary><strong>꼬리질문 대비: 실행 중 오류도 막아주나요?</strong></summary>

- **실행 중 오류는 안 막아줍니다**: 파이썬 타입 힌트는 **실행 전에 편집기·정적 검사 도구가 실수를 미리 알려주는 용도**입니다.
- **실행 중 값 검사**: 날짜 형식 오류나 0 이하 금액 같은 실제 입력 오류는 `models.py`의 검증 함수(`valid_date`, `positive_int`)가 따로 잡습니다.

</details>

---

## 보너스 과제 (저장 원자성 강화)
- 거래를 수정·삭제할 때 원본 파일에 바로 쓰지 않고, **임시 파일(연습장)에 끝까지 먼저 쓴 뒤 원본과 한 번에 교체**합니다 ([`storage.py`](budget_app/storage.py#L15-L29)).
- 쓰는 도중에 오류가 나도 임시 파일만 지워지고 기존 거래 내역은 그대로 안전하게 남습니다.

![보너스 저장 원자성 강화 구조](images/storage-atomic.svg)

---

## 바로 복사해서 시연하기 (`python`이 안 되면 `py`로 실행)

1. **도움말 확인**
```bat
python -m budget_app -help
```
2. **거래 추가 (대화형 입력)**
```bat
python -m budget_app add
```
*(입력 예시: 날짜 `2024-01-15` → 타입 `expense` → 카테고리 `food` → 금액 `15000` → 메모 `점심` → 태그 `학교`)*
3. **최신 거래 목록 보기**
```bat
python -m budget_app list -limit 5
```
4. **카테고리 검색**
```bat
python -m budget_app search -category food
```
5. **1월 예산 10,000원 설정**
```bat
python -m budget_app budget set -month 2024-01 -amount 10000
```
6. **1월 요약 & 예산 초과 경고 확인**
```bat
python -m budget_app summary -month 2024-01 -top 3
```
7. **CSV 내보내기**
```bat
python -m budget_app export -out result.csv -month 2024-01
```
8. **자동 테스트 실행 (16개 테스트 전부 확인)**
```bat
python -m unittest discover -s tests -v
```

### 그 외 명령어 (`update`는 옵션 방식 고정)
```bat
python -m budget_app category add -name 간식
python -m budget_app category list
python -m budget_app category remove -name 간식
python -m budget_app update -id TX-실제ID -amount 12000
python -m budget_app delete -id TX-실제ID
python -m budget_app import -from result.csv
```
- 저장 폴더 변경: `-data-dir 경로` / `export`는 `-month` 또는 `-from`·`-to` 조건 필수.

---

## 가져오기 / 내보내기 CSV 형식 (UTF-8, 첫 줄 헤더 포함)

| 열 이름 | 필수 여부 | 설명 |
| --- | --- | --- |
| `date` | 필수 | 날짜 (`YYYY-MM-DD`) |
| `type` | 필수 | 수입(`income`) 또는 지출(`expense`) |
| `category` | 필수 | 등록된 카테고리 |
| `amount` | 필수 | 양의 정수 |
| `memo` | 선택 | 메모 문자열 |
| `tags` | 선택 | 쉼표(`,`)로 구분한 태그 |

```csv
date,type,category,amount,memo,tags
2024-01-15,expense,food,15000,점심,"식사,학교"
```
