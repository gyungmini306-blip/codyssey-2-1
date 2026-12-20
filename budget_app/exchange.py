"""CSV 파일로 거래를 가져오거나 내보낸다."""

import csv
from pathlib import Path
from typing import Iterator

from .models import Filters, LedgerError, Transaction
from .service import BudgetService
from .storage import atomic_text


COLUMNS = ("date", "type", "category", "amount", "memo", "tags")


def read_csv(path: Path, service: BudgetService) -> Iterator[Transaction]:
    names = service.store.category_names()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        # 긴 메모도 다시 읽을 수 있도록 가져오는 동안만 한 칸의 길이 제한을 늘린다.
        original_limit = csv.field_size_limit()
        # Windows의 이전 Python 버전은 32비트 정수까지만 받는다.
        file_limit = min(path.stat().st_size, 2**31 - 1)
        try:
            if file_limit > original_limit:
                csv.field_size_limit(file_limit)
            header = next(reader, [])
            missing = set(COLUMNS[:4]) - set(header)
            unknown = set(header) - set(COLUMNS)
            duplicates = len(header) != len(set(header))
            if missing or unknown or duplicates:
                raise LedgerError("CSV 헤더가 올바르지 않습니다.",
                                  "필수 열은 date,type,category,amount이며 선택 열은 memo,tags입니다.")
            for cells in reader:
                if not cells:
                    continue
                try:
                    if len(cells) != len(header):
                        raise LedgerError("열 개수가 다릅니다.", '쉼표가 든 메모와 태그는 큰따옴표로 묶으세요.')
                    tx = Transaction.create(**dict(zip(header, cells)))
                    service.require_category(tx.category, names)
                except LedgerError as exc:
                    raise LedgerError(f"CSV {reader.line_num}행: {exc}", exc.hint) from exc
                yield tx
        except csv.Error as exc:
            raise LedgerError(f"CSV {reader.line_num}행: {exc}", "큰따옴표와 열 구분을 확인하세요.") from exc
        finally:
            csv.field_size_limit(original_limit)


def import_csv(service: BudgetService, path: Path) -> int:
    service.store.check_csv_path(path)
    # 새 CSV만 검사하고 날짜순으로 정렬한다. 잘못된 행이 있으면 저장 전에 중단된다.
    incoming = sorted(read_csv(path, service), key=lambda tx: tx.date, reverse=True)
    if incoming:
        service.store.merge_transactions(incoming)
    return len(incoming)


def export_csv(service: BudgetService, path: Path, filters: Filters) -> int:
    if filters.month and (filters.start or filters.end):
        raise LedgerError("월과 기간 조건이 함께 지정되었습니다.", "-month 또는 -from과 -to 한 쌍을 사용하세요.")
    if not filters.month and not (filters.start and filters.end):
        raise LedgerError("내보낼 기간이 필요합니다.", "-month 또는 -from과 -to 한 쌍을 지정하세요.")
    service.store.check_csv_path(path)
    count = 0
    with atomic_text(path, encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        for tx in service.search(filters):
            writer.writerow((tx.date, tx.type, tx.category, tx.amount, tx.memo, ",".join(tx.tags)))
            count += 1
    return count
