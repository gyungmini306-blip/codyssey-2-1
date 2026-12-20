# 나만의 용돈 기입장

수입과 지출을 기록하고 월별 잔액과 예산 초과 여부를 확인하는 콘솔 가계부다. Python 3.10 이상에서 표준 라이브러리만 사용한다.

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

## 코드 흐름과 보너스

`cli.py`가 명령을 받고 `models.py`가 값을 검사한다. `service.py`가 검색과 계산을 맡고 `storage.py`가 파일을 읽고 쓴다. CSV 입출력은 `exchange.py`에서 처리한다.

**보너스 · 저장 원자성 강화** — 수정·삭제 결과를 임시 파일에 먼저 쓴다. 모두 성공하면 `os.replace`로 원본과 교체한다. 중간에 실패하면 기존 거래가 남는다.

## 코드 설명

1. **제너레이터를 왜 썼나?** `yield`로 거래를 한 건씩 읽는다. 최신순으로 저장해 두므로 `list -limit 5`는 다섯 건을 읽으면 멈춘다.
2. **데코레이터는 어디에 쓰나?** `@handle_errors`가 명령마다 반복되는 오류 안내와 종료 코드 처리를 맡는다.
3. **타입 힌트는 어떻게 읽나?** `summarize(month: str, top: int) -> Summary`는 월 문자열과 순위 개수를 받아 월별 집계 결과를 반환한다.

자동 테스트는 `python -m unittest discover -s tests -v`로 실행한다. 테스트에는 임시 폴더를 사용한다.
