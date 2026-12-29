# 나만의 용돈 기입장 (`budget_app`)

- **실행 환경**: 파이썬 3.10 이상 (별도 라이브러리 설치 불필요)
- **실행 위치**: `budget_app` 폴더와 `README.md`가 같이 보이는 폴더에서 주소창에 `cmd` 입력 후 실행 (`python`이 안 되면 `py` 사용)

```bat
python -m budget_app -help
```

## 과제 소개
파이썬 기본 기능만으로 만든 터미널 용돈 기입장입니다.
수입·지출 추가·목록·검색·수정·삭제, 월별 요약, 예산 초과 경고, 카테고리 관리, CSV 입출력까지 10가지 기능을 지원합니다.

- **터미널 프로그램(CLI)**: 명령어를 쳐서 실행하는 프로그램
- **JSONL 파일**: 거래 1건을 한 줄씩 저장하는 텍스트 파일
- **CSV 파일**: 엑셀에서 열리는 쉼표 구분 표 파일

![용돈 기입장 핵심 기능과 구조 한눈에 보기](images/overview-map.svg)

---

## 핵심 개념 정리 & 바로 시연 (Q1 ~ Q5)

### Q1. 파일 기반 영구 저장과 CRUD · 검색 · 요약 · 입출력
> **목표**: 파일 기반 저장(JSONL/CSV)으로 데이터를 영구 저장하고, CRUD/검색/요약/입출력을 구현할 수 있다.

- `data/` 폴더에 거래·카테고리·예산 3개 JSONL 파일로 나눠 저장합니다 (`-data-dir` 변경 가능, [`storage.py`](budget_app/storage.py#L58-L89)).
- 한 줄이 거래 1건이라 읽기 좋고, 잠금 파일(`.ledger.lock`)로 동시 수정 충돌을 막습니다.
- 기본 카테고리는 5개(`food`, `transport`, `rent`, `salary`, `etc`)이며 한글 카테고리도 추가할 수 있습니다.

![3개 파일 영구 저장 구조](images/q1-storage.svg)

**시연 (거래 추가 → 예산 설정 → 월별 요약 초과 경고 → CSV 내보내기)**
```bat
python -m budget_app add
```
- 입력 예시: 날짜 `2024-01-15` → 타입 `expense` → 카테고리 `food` → 금액 `15000` → 메모 `점심` → 태그 `학교`
```bat
python -m budget_app budget set -month 2024-01 -amount 10000
```
```bat
python -m budget_app summary -month 2024-01 -top 3
```
```bat
python -m budget_app export -out result.csv -month 2024-01
```

---

### Q2. 클래스 · 모듈 구조화와 계층별 책임
> **목표**: 콘솔 프로그램을 클래스/모듈로 구조화하고, 각 계층(모델/저장소/서비스/CLI)의 책임을 설명할 수 있다.

- 식당 역할 분담처럼 입출력(`cli.py`) · 계산/규칙(`service.py`) · 저장(`storage.py`) · 검수(`models.py`) · CSV(`exchange.py`)로 나눴습니다.
- 실행 순서: `__main__.py` → `cli.py` → `service.py` → `storage.py`/`models.py`
- 거래 모델은 불변 `@dataclass(frozen=True)`로 만들어 실수로 값이 바뀌는 걸 막습니다 ([`models.py`](budget_app/models.py#L65-L82)).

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

**시연 (사용 중인 카테고리 삭제 차단 규칙 확인)**
```bat
python -m budget_app category remove -name food
```

---

### Q3. `yield` 제너레이터 스트리밍 처리
> **목표**: `yield` 기반 제너레이터로 대용량 파일도 스트리밍 처리하는 이유와 동작 방식을 설명할 수 있다.

- `return`처럼 전체를 메모리에 올리지 않고, `yield`로 한 줄씩 꺼내 처리합니다 ([`service.py`](budget_app/service.py#L35-L49)).
- 날짜 최신순으로 저장해 두어 `list -limit 5`는 앞에서 딱 5줄만 읽고 끝납니다.

```mermaid
flowchart LR
    F["거래 내역 파일 (최신순)"] -- "한 줄씩 읽기" --> R["파일 읽기"]
    R -- "한 건씩 검증" --> I["거래 변환"]
    I -- "조건 일치만 전달" --> S["검색 / 최근 5건 (5줄만 읽고 종료)"]
```

```python
# budget_app/service.py
def search(self, filters: Filters) -> Iterator[Transaction]:
    for tx in self.store.iter_transactions():
        if filters.matches(tx):
            yield tx  # 조건에 맞는 1건만 넘기고 잠시 멈춤

def latest(self, limit: int) -> Iterator[Transaction]:
    yield from islice(self.store.iter_transactions(), limit)  # 앞에서 N건만 읽고 종료
```

**시연 (최신 5건 조회 · 조건 검색)**
```bat
python -m budget_app list -limit 5
```
```bat
python -m budget_app search -category food
```

---

### Q4. 데코레이터로 공통 관심사(예외 처리) 분리
> **목표**: 데코레이터로 공통 관심사(로그/예외/시간 측정)를 분리한 구조와 이유를 설명할 수 있다.

- 명령마다 `try/except`를 복붙하지 않고 `@handle_errors`가 `main()`을 감싸 한곳에서 처리합니다 ([`cli.py`](budget_app/cli.py#L23-L42)).
- 오류 시 스택트레이스 대신 `[오류]` + `[힌트]`만 출력합니다. (종료 코드: 정상 `0` · 입력/파일 오류 `1` · 문법 오류 `2`)

![데코레이터 공통 오류 처리 구조](images/q4-decorator.svg)

```python
# budget_app/cli.py
def handle_errors(func: Callable[..., int]) -> Callable[..., int]:
    @wraps(func)
    def wrapped(argv: list[str] | None = None) -> int:
        try:
            return func(argv)                  # 실제 명령(main) 실행
        except LedgerError as exc:
            error_message(str(exc), exc.hint)  # [오류] + [힌트] 출력
        return 1                               # 오류 종료 코드 1
    return wrapped
```

**시연 (없는 ID 삭제로 `[오류]` + `[힌트]` 출력 확인)**
```bat
python -m budget_app delete -id TX-000000000000
```

---

### Q5. 타입 힌트와 입출력 계약
> **목표**: 타입 힌트를 통해 입출력 계약을 명확히 했을 때 얻는 이점을 실제 코드 예로 설명할 수 있다.

- 함수 첫 줄에 입력·출력 타입을 적어 무엇을 받고 돌려주는지 바로 알 수 있습니다 ([`service.py`](budget_app/service.py#L104-L116)).
- 실행 전 편집기·검사 도구가 실수를 미리 알려주며, 실행 중 값 검사는 `models.py` 검증 함수가 담당합니다.

![타입 힌트 입출력 약속](images/q5-typing.svg)

```python
# budget_app/service.py — 월(문자열)과 순위 개수(정수)를 받아 요약 결과(Summary) 반환
def summarize(self, month: str, top: int) -> Summary:
```

---

## 보너스 과제 (저장 원자성 강화)
- 수정·삭제 시 임시 파일에 끝까지 먼저 쓴 뒤 `os.replace`로 원본과 한 번에 교체합니다 ([`storage.py`](budget_app/storage.py#L15-L32)).
- 도중에 오류가 나도 임시 파일만 지워지고 기존 거래는 그대로 남습니다.

![보너스 저장 원자성 강화 구조](images/storage-atomic.svg)

```python
# budget_app/storage.py
with tmp:
    yield tmp                    # 1. 임시 파일에 변경 내용을 끝까지 기록
    tmp.flush()
    os.fsync(tmp.fileno())       # 2. 디스크에 완전히 저장
os.replace(tmp.name, path)       # 3. 끝까지 성공했을 때만 원본 파일 교체
```

**시연 (원자적 교체 실패 복구 포함 16개 자동 테스트 실행)**
```bat
python -m unittest discover -s tests -v
```

---

## 그 외 명령어 참고 (`update`는 옵션 방식 고정)
```bat
python -m budget_app category add -name 간식
python -m budget_app category list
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
