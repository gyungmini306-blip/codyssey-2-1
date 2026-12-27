# 나만의 용돈 기입장 (`budget_app`)

- **실행 환경**: Python 3.10 이상 (추가 설치 없이 기본 라이브러리만 사용)
- **실행 위치**: **`budget_app` 폴더와 `README.md`가 같이 보이는 폴더**에서 실행해야 합니다.
  - *(GitHub ZIP을 풀었을 때 폴더가 한 겹 더 감싸져 있다면 한 번 더 안으로 들어가서, 폴더 주소창에 `cmd`를 입력해 터미널을 여세요.)*

**실행 확인** *(Windows에서 `python`이 안 되면 `py`로 실행)*
```bat
python -m budget_app -help
```

**자동 테스트 실행 (16개 테스트)**
```bat
python -m unittest discover -s tests -v
```

## 과제 소개
외부 라이브러리 없이 파이썬 기본 기능만으로 만든 **터미널 용돈 기입장(가계부)**입니다.
수입·지출을 **추가·목록 조회·검색·수정·삭제**할 수 있고, **월별 요약, 예산 초과 경고, 카테고리 관리, CSV 파일 가져오기/내보내기**까지 총 10가지 기능을 지원합니다.

- **터미널 프로그램(CLI)**: 마우스 대신 명령어를 입력해 실행하는 프로그램
- **JSONL 파일**: 거래 1건을 한 줄씩 저장하는 텍스트 파일 형식
- **CSV 파일**: 엑셀에서도 바로 열 수 있는 쉼표 구분 표 파일

![용돈 기입장 핵심 기능과 구조 한눈에 보기](images/overview-map.svg)

---

## 핵심 개념 정리 (Q1 ~ Q5)

### Q1. 파일 영구 저장과 10가지 기능
- 프로그램을 꺼도 기록이 사라지지 않게 `data/` 폴더에 **거래 · 카테고리 · 예산 3개 파일**로 나눠 저장합니다 (`-data-dir`로 폴더 변경 가능) ([`storage.py`](budget_app/storage.py#L54-L82)).
- 첫 실행 시 저장 파일과 기본 카테고리(식비·교통·월세·급여·기타)가 자동으로 만들어지며, 10가지 기능(추가·조회·검색·수정·삭제·월별 요약·예산·카테고리·가져오기·내보내기)을 모두 지원합니다.
- 이미 거래에서 사용 중인 카테고리는 실수로 지워지지 않게 삭제를 막아 데이터를 보호합니다.

![3개 파일 영구 저장 구조](images/q1-storage.svg)

### Q2. 클래스와 모듈 4계층 분리
- 한 파일에 모든 코드를 몰아넣으면 고치기 어렵고 오류도 커집니다.
- **식당의 역할 분담**처럼 입출력·계산·저장·검수를 4계층으로 나눴습니다.
  - **입출력(`cli.py`)**: 명령어와 옵션을 받고 결과를 화면에 출력
  - **계산·규칙(`service.py`)**: 월별 합계·지출 순위 계산, 카테고리 규칙 검사
  - **파일 저장(`storage.py`)**: 3개 파일 읽기/쓰기, 동시 실행 잠금
  - **데이터·검수(`models.py`)**: 거래 형식 정의, 날짜·금액·타입 검증
  - **CSV 입출력(`exchange.py`)**: CSV 파일 검증 및 가져오기·내보내기

```mermaid
flowchart TD
    U["터미널 명령 입력"] --> D["공통 오류 처리 보호막 (데코레이터)"]
    D --> CLI["입출력 (cli.py)"]
    CLI --> SVC["계산 · 규칙 (service.py)"]
    CLI --> EXC["CSV 가져오기 · 내보내기 (exchange.py)"]
    SVC --> MOD["데이터 형식 · 검수 (models.py)"]
    SVC --> STO["파일 저장 (storage.py)"]
    STO --> F1["거래 내역 파일"]
    STO --> F2["카테고리 파일"]
    STO --> F3["월별 예산 파일"]
```

### Q3. 제너레이터(`yield`) 스트리밍 처리
- 거래 내역이 수만 건으로 커졌을 때 파일 전체를 메모리에 한꺼번에 올리면 메모리가 낭비됩니다.
- **책을 한 번에 다 외우지 않고 한 쪽씩 넘겨 읽듯**, `yield` 제너레이터로 파일에서 한 줄씩 읽고 조건에 맞는 거래만 바로 넘겨줍니다 ([`service.py`](budget_app/service.py#L35-L45)).
- 거래를 날짜 최신순으로 저장해 두어서, 최근 5건 조회(`list -limit 5`)도 앞에서 **딱 5줄만 읽고 끝납니다.**

```mermaid
flowchart LR
    F["거래 내역 파일 (최신순)"] -- "한 줄씩 읽기" --> R["파일 읽기"]
    R -- "한 건씩 검증" --> I["거래 변환"]
    I -- "조건 일치만 전달" --> S["검색 / 최근 5건 (5줄만 읽고 종료)"]
```

### Q4. 데코레이터로 공통 오류 처리 분리
- 명령어마다 오류 처리 코드를 똑같이 반복해서 쓰면 코드가 길어지고 오류 안내 형식도 제각각이 됩니다.
- 그래서 실행 함수 위에 **공통 오류 처리 데코레이터(`@handle_errors`)**를 붙여 한곳으로 모았습니다 ([`cli.py`](budget_app/cli.py#L24-L39)).
- 어떤 명령에서 오류가 나도 복잡한 에러 코드 대신 **`[오류]` + `[힌트]`**만 깔끔하게 출력하고, 정상은 `0`·오류는 `1`로 종료합니다.

![데코레이터 공통 오류 처리 구조](images/q4-decorator.svg)

### Q5. 타입 힌트와 입출력 약속
- 함수 첫 줄에 어떤 종류의 값(문자열·정수 등)을 받고 어떤 결과를 돌려주는지 미리 적어두는 기능입니다.
- 예를 들어 월별 요약 함수는 **조회 월(문자열)과 순위 개수(정수)를 받아 요약 결과 묶음을 돌려준다**는 약속이 첫 줄에 바로 드러납니다 ([`service.py`](budget_app/service.py#L101)).
- 덕분에 코드를 다 읽지 않아도 입출력을 바로 이해할 수 있고, 실행 전에 타입 실수를 미리 잡을 수 있습니다.

![타입 힌트 입출력 약속](images/q5-typing.svg)

---

## 보너스 과제 (저장 원자성 강화)
- 거래를 수정하거나 삭제할 때 원본 파일에 바로 덮어쓰면, 도중에 오류가 났을 때 기존 기록이 깨질 수 있습니다.
- 이를 막기 위해 **임시 파일(연습장)에 변경 내용을 끝까지 먼저 쓴 뒤, 다 써졌을 때만 원본 파일과 한 번에 교체**합니다 ([`storage.py`](budget_app/storage.py#L15-L29)).
- 쓰는 도중에 실패하면 임시 파일만 지워지고 기존 거래 내역은 그대로 안전하게 남습니다.

![보너스 저장 원자성 강화 구조](images/storage-atomic.svg)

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
- 저장 폴더 변경: `-data-dir 경로` / `export`는 `-month` 또는 `-from`·`-to` 조건 필수.

---

## 가져오기 / 내보내기 CSV 스키마 (UTF-8, 헤더 포함)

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
