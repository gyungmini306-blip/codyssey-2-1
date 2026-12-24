# 나만의 용돈 기입장

수입과 지출을 기록하고 월별 잔액과 예산 초과 여부를 확인하는 콘솔 가계부다. Python 3.10 이상에서 표준 라이브러리만 사용한다.

## 과제 목표

- 거래를 추가·조회·수정·삭제하고 검색과 월별 집계를 구현한다.
- 프로그램을 다시 실행해도 기록이 남도록 파일에 저장한다.
- **제너레이터로 한 건씩 읽고, 데코레이터로 오류를 처리하고, 타입 힌트로 입출력 형식을 표시한다.**

**먼저 볼 부분**은 `search`다. 명령을 입력한 뒤 어디서 거래를 읽고, 어떤 조건을 검사하고, 어떻게 결과를 출력하는지 따라가면 된다.

<details>
<summary><strong>파일별 역할과 핵심 개념 펼치기</strong></summary>

| 파일 | 역할 |
| --- | --- |
| [`__main__.py`](budget_app/__main__.py) | `python -m budget_app`으로 실행할 때 시작하는 파일 |
| [cli.py](budget_app/cli.py) | `argparse`로 명령과 옵션을 구분하고 결과를 출력한다. |
| [models.py](budget_app/models.py) | 거래 한 건을 `Transaction`에, 검색 조건을 `Filters`에 담고 값을 검사한다. |
| [service.py](budget_app/service.py) | 거래를 관리하고 검색과 월별 집계를 수행한다. |
| [storage.py](budget_app/storage.py) | JSONL 파일을 한 줄씩 읽고 변경 결과를 저장한다. |
| [exchange.py](budget_app/exchange.py) | CSV 파일로 거래를 가져오거나 내보낸다. |

- **CLI**는 터미널에서 명령어로 프로그램을 조작하는 방식이다.
- **CRUD**는 데이터의 생성(`add`), 조회(`list`), 수정(`update`), 삭제(`delete`)를 뜻한다.
- **클래스**는 같은 종류의 데이터와 동작을 묶는 틀이다. `@dataclass`를 붙이면 필드에 맞춰 초기화 함수 등을 자동으로 만든다.
- **JSONL**은 한 줄에 JSON 객체 하나를 저장한다. **CSV**는 쉼표로 열을 구분하며 외부 파일과 거래를 주고받을 때 쓴다.

</details>

<details>
<summary><strong>검색 코드와 제너레이터·데코레이터·타입 힌트 펼치기</strong></summary>

### 1. 제너레이터로 한 건씩 검색하기

`python -m budget_app search -category food`를 실행하면 `cli.py`가 검색 조건을 만든다. [search 함수](budget_app/service.py#L35-L41)는 [iter_transactions](budget_app/storage.py#L121-L132)에서 거래를 한 건씩 받아 조건을 검사한다.

```python
for tx in self.store.iter_transactions():
    if filters.matches(tx):
        yield tx
```

식비, 교통비, 식비 순으로 읽으면 첫 식비를 출력하고 교통비를 건너뛴 뒤 마지막 식비를 출력한다. 거래 전체를 메모리에 올릴 필요가 없다.

### 2. 데코레이터로 오류 처리하기

```python
@handle_errors
def main(argv: list[str] | None = None) -> int:
```

[handle_errors](budget_app/cli.py#L24-L39)가 `main`을 감싸 여러 명령에서 발생하는 오류를 한곳에서 처리한다. 예를 들어 잘못된 날짜를 검색하면 원인과 해결 방법을 보여 주고 오류 코드 1을 반환한다.

### 3. 타입 힌트 읽기

[summarize 함수](budget_app/service.py#L101)의 `month: str`은 조회 월을 문자열로, `top: int`는 순위 개수를 정수로 받는다는 뜻이다. `-> Summary`는 월별 집계 결과를 반환한다는 뜻이다. 실제 날짜와 금액의 유효성은 별도 코드로 검사한다.

</details>

## 실행 예시

`budget_app` 폴더가 보이는 위치에서 실행한다.

```bat
python -m budget_app -help
python -m budget_app add
```

날짜, 유형, 카테고리, 금액, 메모, 태그 순으로 입력한다. 틀린 항목은 다시 묻는다. 마지막 두 항목은 Enter로 건너뛸 수 있다.

```text
2024-01-15
expense
food
15000
점심
식사,학교
```

```bat
python -m budget_app list -limit 5
python -m budget_app budget set -month 2024-01 -amount 10000
python -m budget_app summary -month 2024-01 -top 3
```

위 거래만 있으면 지출은 15,000원, 잔액은 −15,000원이다. 예산 10,000원의 150%를 사용해 5,000원 초과 경고가 나온다.

## 주요 명령

각 예시 앞에 `python -m budget_app`을 붙인다. 모든 하위 명령은 `-help`를 지원한다. `TX-실제ID`는 목록에 표시된 ID 전체로 바꾼다.

| 명령 예시 | 동작 |
| --- | --- |
| `add` | 거래 입력 후 고유 ID 발급 |
| `list -limit 5` | 거래일이 최신인 순서로 조회. 기본 10건 |
| `search -from 2024-01-01 -to 2024-01-31 -type expense -category food -q 점심 -tag 학교` | 기간 양끝 포함. 입력한 조건을 모두 만족하는 거래만 출력 |
| `summary -month 2024-01 -top 3` | 총수입, 총지출, 잔액, 지출 상위 항목과 예산 사용률 |
| `budget set -month 2024-01 -amount 10000` | 월 예산 설정 또는 변경. 조회는 `budget get -month 2024-01` |
| `category add -name 간식` | `category list`로 조회. `category remove -name 간식`은 미사용 항목만 삭제 |
| `update -id TX-실제ID -amount 12000` | 옵션으로 지정한 값만 수정. ID 유지 |
| `delete -id TX-실제ID` | 해당 거래 삭제 |
| `import -from input.csv` | CSV를 검사한 뒤 새 ID로 등록하고 건수 출력 |
| `export -out result.csv -month 2024-01` | 지정 월을 저장. 월 대신 `-from 2024-01-01 -to 2024-01-07`도 가능 |

- 검색은 메모의 일부만 입력해도 된다. 태그는 하나가 정확히 일치해야 한다.
- 수정 옵션은 `-date`, `-type`, `-category`, `-amount`, `-memo`, `-tags`다.
- 종료 코드는 성공 0, 입력·파일 오류 1, 명령 문법 오류 2다. 오류가 나면 원인과 해결 방법을 표시한다.

## 저장 파일과 CSV

기본 저장 폴더는 실행 위치의 `data/`다. 처음 실행하면 아래 파일을 자동으로 만든다. 각 줄에 JSON 객체 한 개를 UTF-8로 저장한다. 다른 폴더는 `-data-dir 경로`로 지정한다.

| 파일 | 한 줄에 저장하는 값 |
| --- | --- |
| `transactions.jsonl` | id, date, type, category, amount, memo, tags 배열 |
| `categories.jsonl` | name. 기본값은 food, transport, rent, salary, etc |
| `budgets.jsonl` | month, amount |

CSV 첫 줄에는 열 이름을 쓴다. 날짜(YYYY-MM-DD), 유형(income 또는 expense), 등록된 카테고리, 금액(양의 정수)은 필수다. 메모와 태그는 선택이다.

```csv
date,type,category,amount,memo,tags
2024-01-15,expense,food,15000,점심,"식사,학교"
```

가져올 CSV만 메모리에서 날짜순으로 정렬한다. 잘못된 행이 있으면 행 번호와 원인을 알리고 전체 등록을 취소한다. 내보내기는 UTF-8 BOM으로 저장한다.

## 보너스 · 저장 원자성 강화

[atomic_text 함수](budget_app/storage.py#L16-L29)는 수정·삭제 결과를 임시 파일에 먼저 쓴다. 쓰기가 끝난 뒤 `os.replace`로 원본과 교체한다. 교체 전에 오류가 나면 기존 거래가 그대로 남는다.

## 동료평가 예상 질문

<details>
<summary><strong>질문 3개와 짧은 답변 펼치기</strong></summary>

1. **`return`과 `yield`의 차이는?** `return`은 함수를 끝낸다. `yield`는 값을 하나 건네고 멈췄다가 다음 요청에서 이어서 실행한다.
2. **거래가 많아도 최근 5건만 읽을 수 있는 이유는?** 최신순으로 저장하므로 `list -limit 5`는 앞에서 다섯 건을 받으면 읽기를 멈춘다.
3. **데코레이터를 왜 사용했나?** 여러 명령에서 반복되는 오류 안내와 종료 코드 처리를 한곳에서 관리하기 위해서다.

</details>

## 테스트

자동 테스트는 `python -m unittest discover -s tests -v`로 실행한다. 테스트에는 임시 폴더를 사용한다.
