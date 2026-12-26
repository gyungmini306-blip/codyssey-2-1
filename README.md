# 나만의 용돈 기입장 (`budget_app`)

- **실행 환경**: Python 3.10 이상 (표준 라이브러리만 사용, 별도 설치 없음)
- **실행 방법**: 프로젝트 폴더에서 `python -m budget_app <명령> [옵션]` (모든 명령 `-help` 지원)
- **테스트 실행**: `python -m unittest discover -s tests -v`

---

## 핵심 개념 한눈에 설명하기

### 1. 데이터는 어떻게 저장하고 지키나요?
> **한 줄 요약**: `data/` 폴더에 JSONL 파일 3개로 나눠 저장하고, 수정·삭제 시 임시 파일로 먼저 써서 데이터 손상을 막았습니다.

- **3개 저장 파일** (`-data-dir`로 경로 변경 가능):
  - `transactions.jsonl` — 거래 내역 (최신순 유지)
  - `categories.jsonl` — 카테고리 목록 (초기 기본값: `food`, `transport`, `rent`, `salary`, `etc`)
  - `budgets.jsonl` — 월별 예산
- **보너스 (저장 원자성 강화)**: 수정·삭제할 때 원본을 바로 덮어쓰지 않고 임시 파일에 다 쓴 뒤 `os.replace()`로 한 번에 교체합니다. 중간에 오류가 나도 기존 거래가 안전하게 남습니다 ([`storage.py`](budget_app/storage.py#L15-L29)).

---

### 2. 왜 파일과 클래스를 4계층으로 나눴나요?
> **한 줄 요약**: 화면 입력·업무 규칙·파일 저장·데이터 형식을 분리해서, 한쪽을 고쳐도 다른 쪽이 깨지지 않게 했습니다.

| 계층 (파일) | 주요 클래스 | 맡은 일 |
| --- | --- | --- |
| **CLI** ([`cli.py`](budget_app/cli.py)) | `Parser` | 명령어/옵션(`-`) 받기, 대화형 입력, 결과 출력 |
| **서비스** ([`service.py`](budget_app/service.py)) | `BudgetService`, `Summary` | 거래 추가·검색·수정·삭제, 월별 합계, 사용 중 카테고리 삭제 차단 |
| **저장소** ([`storage.py`](budget_app/storage.py)) | `LedgerStore` | JSONL 3개 파일 읽기/쓰기, 스트리밍 조회, 안전한 파일 교체 |
| **모델** ([`models.py`](budget_app/models.py)) | `Transaction`, `Filters` | `@dataclass`로 거래 구조 정의, 날짜·금액·타입 검증 |
| **입출력** ([`exchange.py`](budget_app/exchange.py)) | `import_csv`, `export_csv` | CSV 가져오기(오류 시 전체 취소) · 내보내기 |

---

### 3. `yield` 제너레이터로 스트리밍 처리한 이유는?
> **한 줄 요약**: 거래가 많아져도 파일 전체를 메모리에 올리지 않고, 한 줄씩 꺼내 처리하기 위해서입니다.

- `read_records()` → `iter_transactions()` → `search()`가 모두 `yield`로 연결되어 한 건씩 읽고 바로 전달합니다 ([`service.py`](budget_app/service.py#L35-L41)).
- 파일이 최신순으로 저장돼 있어서 `list -limit 5`는 앞에서 **딱 5건만 읽고 멈춥니다** ([`service.py`](budget_app/service.py#L43-L45)).

```python
for tx in self.store.iter_transactions():
    if filters.matches(tx):
        yield tx
```

---

### 4. 데코레이터로 무엇을 왜 분리했나요?
> **한 줄 요약**: 모든 명령에서 생기는 오류 처리를 `@handle_errors` 한곳으로 모아 중복을 없앴습니다.

- 명령어마다 `try/except`를 반복해서 쓰지 않고, `main()` 위에 `@handle_errors`만 붙였습니다 ([`cli.py`](budget_app/cli.py#L24-L39), [`L216`](budget_app/cli.py#L216)).
- 어떤 오류가 나도 스택트레이스 대신 **`[오류]` + `[힌트]`** 메시지를 출력하고, 정상은 `0`·오류는 `1`로 종료합니다.

---

### 5. 타입 힌트를 쓰면 뭐가 좋나요?
> **한 줄 요약**: 함수가 뭘 받고 뭘 돌려주는지 첫 줄만 보고 바로 알 수 있고, 실수를 미리 잡을 수 있습니다.

- 예시 ([`service.py`](budget_app/service.py#L101)):
  ```python
  def summarize(self, month: str, top: int) -> Summary:
  ```
- 본문을 다 읽지 않아도 `month`(문자열), `top`(정수)을 받아 `Summary` 결과를 돌려준다는 약속이 분명해집니다.

---

## 주요 명령어 예시

`update`는 **옵션 방식**으로 고정되어 있습니다.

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

- `export`는 `-month YYYY-MM` 또는 `-from YYYY-MM-DD -to YYYY-MM-DD` 중 하나가 필수입니다.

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
