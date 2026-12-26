# 나만의 용돈 기입장 (`budget_app`)

Python 3.10+ **표준 라이브러리만**으로 구현한 파일 기반 콘솔 가계부 프로그램입니다.
이 문서만 순서대로 보면서 **실행 방법 → 과제 목표별 설계 설명 → 코드 위치**를 바로 설명할 수 있도록 정리했습니다.

---

## 1. 빠른 시작 및 실행 방법

- **실행 환경**: Python 3.10 이상 (외부 패키지 설치 불필요)
- **실행 위치**: `budget_app` 폴더와 `README.md`가 있는 프로젝트 루트에서 실행합니다.
- **도움말**: 모든 명령은 `-help` 옵션으로 사용법을 확인할 수 있습니다. (`python -m budget_app -help`, `python -m budget_app search -help`)

### 기본 사용 흐름 예시 (예산 10,000원, 점심 지출 15,000원)
```bat
:: 1) 대화형으로 거래 추가 (날짜/타입/카테고리/금액/메모/태그)
python -m budget_app add

:: 2) 식비 카테고리만 스트리밍 검색
python -m budget_app search -category food

:: 3) 1월 예산 설정 및 월별 요약(초과 경고 확인)
python -m budget_app budget set -month 2024-01 -amount 10000
python -m budget_app summary -month 2024-01 -top 3
```
- `add`에서 금액에 `0`이나 잘못된 날짜를 입력하면 **틀린 항목만 다시 입력**받습니다.
- 위 예시에서 수입 0원, 지출 15,000원, 예산 10,000원이면 잔액 `-15,000원`, 예산 사용률 `150.0%`, `5,000원 초과 경고`가 출력됩니다.

---

## 2. 과제 목표별 핵심 설명 (발표·리뷰 가이드)

### 2-1. 파일 기반 영구 저장(JSONL)과 CRUD · 검색 · 요약 · 입출력
- **저장 구조**: 첫 실행 시 `./data`(또는 `-data-dir`로 지정한 경로)에 **3개 파일**이 자동 생성됩니다.
  - `transactions.jsonl`: 거래 내역(한 줄 = JSON 객체 1건, 거래일 최신순 유지)
  - `categories.jsonl`: 등록된 카테고리(초기 기본값: `food`, `transport`, `rent`, `salary`, `etc`)
  - `budgets.jsonl`: 월별 예산(`month`, `amount`)
- **보너스 과제 · 저장 원자성 강화** ([`storage.py`](budget_app/storage.py#L15-L29)):
  - 거래를 추가·수정·삭제할 때 원본 파일을 바로 덮어쓰지 않고, 같은 폴더의 임시 파일에 모두 쓴 뒤 `fsync()` + `os.replace()`로 교체합니다.
  - 도중에 오류가 나도 원본 데이터가 깨지지 않으며, `.ledger.lock` 파일 잠금으로 동시 실행 충돌도 막습니다 ([`storage.py`](budget_app/storage.py#L62-L82)).

### 2-2. 클래스 · 모듈 구조화와 계층별 책임 분리
한 파일에 코드를 몰아넣지 않고 **CLI → 서비스 → 저장소 / 모델 / CSV 입출력**으로 역할을 분리해, 입출력 방식이 바뀌어도 업무 규칙이나 저장 로직을 건드리지 않게 설계했습니다.

| 계층 / 모듈 | 핵심 클래스 · 함수 | 맡은 책임 |
| --- | --- | --- |
| 진입점 [`__main__.py`](budget_app/__main__.py) | `main()` 호출 | `python -m budget_app` 실행 진입점 및 종료 코드 반환 |
| CLI [`cli.py`](budget_app/cli.py) | `Parser`, `@handle_errors`, `main()` | `-` 옵션 파싱, 대화형 입력, 결과 출력, 공통 예외 처리 |
| 서비스 [`service.py`](budget_app/service.py) | `BudgetService`, `Summary` | 거래 추가·검색·수정·삭제, 사용 중 카테고리 삭제 차단, 월별 합계/TOP N 계산 |
| 저장소 [`storage.py`](budget_app/storage.py) | `LedgerStore`, `atomic_text`, `read_records` | JSONL 3개 파일 읽기/쓰기, 스트리밍 조회, 최신순 병합(`heapq.merge`), 원자적 교체·잠금 |
| 모델 [`models.py`](budget_app/models.py) | `Transaction`, `Filters`, `LedgerError` | `@dataclass(frozen=True)` 불변 데이터 구조 정의 및 날짜/금액/타입/카테고리 검증 |
| 입출력 [`exchange.py`](budget_app/exchange.py) | `read_csv`, `import_csv`, `export_csv` | UTF-8 CSV 헤더/행 검증, 일괄 가져오기(오류 시 전체 취소), 기간별 내보내기 |

### 2-3. `yield` 제너레이터로 대용량 파일을 스트리밍 처리하는 이유와 방식
- **왜 사용하는가?**
  - `readlines()`나 리스트로 파일 전체를 한 번에 메모리에 올리면, 거래가 수십만 건 쌓였을 때 메모리 사용량이 급격히 커집니다.
  - `yield` 제너레이터는 **필요한 순간에 한 줄씩만 읽고 전달**하므로 메모리 사용량이 일정합니다.
- **이 프로젝트의 스트리밍 체인**:
  1. [`read_records`](budget_app/storage.py#L32-L41): 파일에서 한 줄씩 JSON 파싱 후 `yield`
  2. [`iter_transactions`](budget_app/storage.py#L117-L128): `read_records`를 받아 `Transaction`으로 검증 후 `yield`
  3. [`search`](budget_app/service.py#L35-L41): 조건(`filters.matches(tx)`)에 맞는 거래만 `yield`
  4. [`latest`](budget_app/service.py#L43-L45): 파일이 최신순으로 저장되어 있으므로 `itertools.islice(..., limit)`로 요청 건수(예: 5건)만 읽고 즉시 중단

  ```python
  # budget_app/service.py
  def search(self, filters: Filters) -> Iterator[Transaction]:
      for tx in self.store.iter_transactions():
          if filters.matches(tx):
              yield tx
  ```

### 2-4. 데코레이터로 공통 관심사(예외 처리 · 종료 코드)를 분리한 이유
- **왜 사용하는가?**
  - `add`, `list`, `search`, `update`, `delete`, `import`, `export`마다 `try/except`를 중복 작성하면 코드가 길어지고 오류 출력 형식이 제각각이 됩니다.
  - 공통 관심사를 데코레이터 한 곳으로 모으면 **핵심 로직은 정상 흐름에만 집중**할 수 있고, 어떤 명령에서 오류가 나도 일관된 `[오류]` + `[힌트]` 메시지와 종료 코드(`1`)를 보장합니다.
- **구현 위치** ([`cli.py`](budget_app/cli.py#L24-L39), [`L216-L217`](budget_app/cli.py#L216-L217)):
  - `@handle_errors`가 `main()`을 감싸 `LedgerError`, `EOFError/KeyboardInterrupt`, `UnicodeError`, `OSError`를 잡아 스택트레이스 없이 원인과 해결 힌트를 출력하고 종료 코드 `1`을 반환합니다.
  - `@wraps(func)`를 사용해 원래 함수의 이름과 메타데이터를 유지합니다.

### 2-5. 타입 힌트로 입출력 계약을 명확히 했을 때의 이점
- **이점**:
  1. **코드 가독성**: 함수 본문을 다 읽지 않아도 매개변수 타입과 반환값 구조를 바로 알 수 있습니다.
  2. **실수 조기 발견**: IDE나 정적 분석 도구가 잘못된 타입 전달(예: `int` 자리에 `str` 전달, `None` 처리 누락)을 실행 전에 경고합니다.
  3. **계층 간 계약 명확화**: `storage` → `service` → `cli`로 넘어가는 데이터 형태(`Iterator[Transaction]`, `Summary`, `dict[str, int]`)가 분명해져 유지보수가 쉬워집니다.
- **실제 코드 예시** ([`service.py`](budget_app/service.py#L101)):
  ```python
  def summarize(self, month: str, top: int) -> Summary:
  ```
  - `month: str`, `top: int`를 받아 `Summary`(총수입·총지출·건수·TOP N·예산) 객체를 반환한다는 계약이 시그니처에 드러납니다. (실제 값의 유효성은 `valid_month`, `positive_int`가 런타임에 별도 검증)

---

## 3. 전체 명령어 및 옵션 정리

모든 옵션은 리눅스 표준 `-`로 통일되어 있습니다(`--`도 호환). `update`는 **옵션 기반 방식**으로 고정되어 있습니다.

| 명령 예시 (`python -m budget_app ...`) | 동작 설명 |
| --- | --- |
| `add` | 대화형으로 거래 추가 후 고유 ID(`TX-...`) 출력 |
| `list -limit 5` | 최신순 거래 목록 조회 (기본 10건, 스트리밍) |
| `search -from 2024-01-01 -to 2024-01-31 -type expense -category food -q 점심 -tag 학교` | 조건에 맞는 거래 최신순 조회 (기간 양끝 포함, 스트리밍) |
| `summary -month 2024-01 -top 3` | 월별 총수입/총지출/잔액, 지출 TOP N, 예산 사용률 및 초과 경고 |
| `budget set -month 2024-01 -amount 10000` | 월 예산 설정 (`budget get -month 2024-01`로 조회) |
| `category add -name 간식` | 카테고리 추가 (`category list` 조회, `category remove -name 간식`은 사용 중이면 차단) |
| `update -id TX-실제ID -amount 12000` | 옵션(`-date`, `-type`, `-category`, `-amount`, `-memo`, `-tags`)으로 지정 필드만 수정 |
| `delete -id TX-실제ID` | 해당 ID 거래 삭제 (없는 ID는 오류 메시지 출력) |
| `import -from input.csv` | CSV 일괄 등록 후 건수 출력 (잘못된 행 발견 시 전체 취소) |
| `export -out result.csv -month 2024-01` | 지정 월 또는 `-from YYYY-MM-DD -to YYYY-MM-DD` 범위 내보내기 |

- **저장 경로 변경**: 모든 명령에 `-data-dir 경로` 옵션 사용 가능 (기본값 `./data`)
- **종료 코드**: 성공 `0`, 입력·파일 오류 `1`, 명령 문법 오류 `2`

---

## 4. 저장 파일 형식 및 Import/Export CSV 스키마

### 저장 파일 (UTF-8 JSONL, 기본 `./data/`)
| 파일 | 저장 필드 |
| --- | --- |
| `transactions.jsonl` | `id`, `date`, `type`, `category`, `amount`, `memo`, `tags`(문자열 배열) |
| `categories.jsonl` | `name` |
| `budgets.jsonl` | `month`, `amount` |

### CSV 스키마 (UTF-8, 헤더 포함)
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

---

## 5. 테스트 실행

```bat
python -m unittest discover -s tests -v
```
임시 폴더에서 CRUD, 스트리밍, 예산/요약, CSV 입출력, 원자적 파일 교체 실패 복구 등 16개 테스트를 검증합니다.
