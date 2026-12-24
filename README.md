# 나만의 용돈 기입장

터미널에 명령어를 입력해 수입과 지출을 기록하는 가계부입니다. 과제의 목표는 **거래를 파일에 안전하게 보관하고, 원하는 내역을 찾아 한 달 동안 쓴 금액을 계산하는 것**입니다.

예를 들어 **한 달 예산이 10,000원인데 점심값으로 15,000원을 쓴 경우**를 살펴보겠습니다.

## 1. 점심값 기록하기

Python 3.10 이상에서 실행합니다. 별도로 설치할 라이브러리는 없습니다. 터미널에서 `budget_app` 폴더와 `README.md`가 함께 보이는 위치로 이동한 뒤 아래 명령을 입력합니다.

```bat
python -m budget_app add
```

`python -m budget_app`은 가계부를 실행하고, 뒤에 붙은 `add`는 거래 한 건을 추가합니다. 프로그램이 묻는 순서대로 아래 값을 한 줄씩 입력합니다.

| 입력 항목 | 입력값 | 의미 |
| --- | --- | --- |
| 날짜 | `2024-01-15` | 돈을 쓴 날 |
| 타입 | `expense` | 지출을 뜻합니다. 수입은 `income`입니다. |
| 카테고리 | `food` | 식비로 분류합니다. |
| 금액 | `15000` | 15,000원을 쉼표 없이 입력합니다. |
| 메모 | `점심` | 어디에 썼는지 기록합니다. |
| 태그 | `식사,학교` | 나중에 찾을 수 있도록 표시합니다. |

메모와 태그는 Enter로 건너뛸 수 있습니다. 저장하면 거래마다 `TX-`로 시작하는 고유 번호가 생깁니다. 같은 날 같은 금액을 두 번 써도 이 번호로 구분해 수정하거나 삭제할 수 있습니다.

## 2. 식비만 찾아보기

```bat
python -m budget_app search -category food
```

`search`는 거래를 찾는 명령이고, `-category food`는 식비만 골라 달라는 조건입니다. 식비, 교통비, 식비 순으로 기록돼 있다면 교통비를 건너뛰고 식비 두 건만 보여 줍니다.

[검색 코드](budget_app/service.py#L35-L41)는 다음과 같이 동작합니다.

```python
for tx in self.store.iter_transactions():
    if filters.matches(tx):
        yield tx
```

첫 줄에서 거래를 한 건 읽고, 둘째 줄에서 조건에 맞는지 검사합니다. 맞으면 셋째 줄의 `yield`가 그 거래를 출력하는 쪽에 건넵니다. 다음 거래가 필요해지면 멈춘 곳에서 이어서 읽습니다.

이렇게 값을 하나씩 건네는 함수를 **제너레이터**라고 합니다. 파일 전체를 한꺼번에 메모리에 올릴 필요가 없습니다. 거래를 최신순으로 저장하므로 `list -limit 5`는 최대 다섯 건만 읽으면 됩니다.

## 3. 한 달 예산과 지출 비교하기

첫 번째 명령으로 1월 예산을 10,000원으로 정하고, 두 번째 명령으로 1월 합계와 지출이 큰 항목을 최대 3개까지 확인합니다.

```bat
python -m budget_app budget set -month 2024-01 -amount 10000
python -m budget_app summary -month 2024-01 -top 3
```

1월에 앞에서 입력한 점심값 한 건만 있으면 다음과 같이 계산됩니다.

| 항목 | 계산 | 결과 |
| --- | --- | --- |
| 잔액 | 수입 0원 − 지출 15,000원 | −15,000원 |
| 예산 사용률 | 지출 15,000원 ÷ 예산 10,000원 × 100 | 150.0% |
| 예산 초과액 | 지출 15,000원 − 예산 10,000원 | 5,000원 |

**예산은 한 달 동안 쓰기로 정한 한도입니다.** 예산을 설정해도 수입은 늘지 않습니다. 이 예시에서는 지출이 한도를 넘었기 때문에 5,000원 초과 경고가 나옵니다.

## 4. 잘못된 입력과 저장 오류 처리하기

- **입력 검사** — 거래를 추가할 때 금액에 0을 입력하면 금액만 다시 묻습니다. 앞에서 입력한 날짜와 카테고리는 그대로 유지합니다.
- **보너스 · 저장 원자성 강화** — [저장 함수](budget_app/storage.py#L16-L29)는 거래를 수정하거나 삭제할 때 결과를 임시 파일에 먼저 씁니다. 끝까지 쓴 뒤 `os.replace`로 원본을 교체합니다. 도중에 쓰기가 실패하면 원래 거래 내역이 남습니다.

## 코드 구성

| 파일 | 역할 |
| --- | --- |
| [`__main__.py`](budget_app/__main__.py) | 프로그램을 시작합니다. |
| [cli.py](budget_app/cli.py) | `argparse`로 명령과 옵션을 구분하고 결과를 출력합니다. |
| [models.py](budget_app/models.py) | 거래 한 건과 검색 조건의 형식을 정하고 입력값을 검사합니다. |
| [service.py](budget_app/service.py) | 거래를 추가·조회·수정·삭제하고 월별 합계를 계산합니다. |
| [storage.py](budget_app/storage.py) | 파일에서 거래를 읽고 변경 결과를 저장합니다. |
| [exchange.py](budget_app/exchange.py) | CSV 파일로 거래를 가져오거나 내보냅니다. |

**클래스**는 같은 종류의 정보를 일정한 형식으로 묶는 틀입니다. 예를 들어 `Transaction`은 점심값 한 건의 날짜, 금액, 메모 등을 한데 묶습니다. `@dataclass`를 붙이면 파이썬이 이 값들을 받아 객체를 만드는 초기화 함수를 자동으로 작성합니다.

**데코레이터**는 기존 함수에 공통 동작을 덧붙입니다. [실행 함수 위의 `@handle_errors`](budget_app/cli.py#L216-L217)는 여러 명령에서 발생하는 오류를 [한곳에서 처리](budget_app/cli.py#L24-L39)해 원인과 해결 방법을 보여 줍니다.

**타입 힌트**는 함수가 어떤 값을 받고 무엇을 돌려주는지 표시합니다. [월별 요약 함수](budget_app/service.py#L101)의 `month: str`은 월을 문자열로, `top: int`는 순위 개수를 정수로 받는다는 뜻입니다. `-> Summary`는 집계 결과를 돌려준다는 뜻입니다. 날짜와 금액이 올바른지는 별도 코드가 검사합니다.

## 참고 자료

<details>
<summary><strong>전체 명령어와 사용 예시</strong></summary>

각 예시 앞에 `python -m budget_app`을 붙입니다. 모든 하위 명령에서 `-help`로 사용법을 볼 수 있습니다. `TX-실제ID`는 목록에 표시된 거래 번호 전체로 바꿉니다.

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

- 메모는 일부 단어로 검색할 수 있습니다. 태그는 개별 태그와 정확히 일치해야 합니다.
- 수정 옵션은 `-date`, `-type`, `-category`, `-amount`, `-memo`, `-tags`입니다.
- 종료 코드는 성공 0, 입력·파일 오류 1, 명령 문법 오류 2입니다.

</details>

<details>
<summary><strong>저장 파일과 CSV 형식</strong></summary>

첫 거래를 기록하면 실행 위치의 `data/` 폴더에 파일이 만들어집니다. `-data-dir 경로`로 저장 위치를 바꿀 수 있습니다. 저장 형식은 한 줄에 JSON 객체 하나를 담는 UTF-8 JSONL입니다.

| 파일 | 한 줄에 저장하는 값 |
| --- | --- |
| `transactions.jsonl` | id, date, type, category, amount, memo, tags 배열 |
| `categories.jsonl` | name. 기본값은 food, transport, rent, salary, etc |
| `budgets.jsonl` | month, amount |

CSV는 쉼표로 열을 구분해 다른 프로그램과 데이터를 주고받는 파일입니다. 첫 줄에 열 이름을 씁니다. 날짜(YYYY-MM-DD), 유형(income 또는 expense), 등록된 카테고리, 금액(양의 정수)은 필수입니다. 메모와 태그는 선택입니다.

```csv
date,type,category,amount,memo,tags
2024-01-15,expense,food,15000,점심,"식사,학교"
```

가져올 CSV만 메모리에서 날짜순으로 정렬합니다. 잘못된 행이 있으면 행 번호와 원인을 알리고 전체 등록을 취소합니다. 내보내기는 UTF-8 BOM으로 저장합니다.

</details>

자동 테스트는 `python -m unittest discover -s tests -v`로 실행합니다. 테스트 데이터는 임시 폴더에 저장합니다.
