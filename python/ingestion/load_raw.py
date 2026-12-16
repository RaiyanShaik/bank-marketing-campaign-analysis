"""Load bank-additional-full.csv into raw.raw_bank_marketing, unchanged, as text.

The load is one transaction: it either finishes with every row or changes nothing.
Run with: make load
"""

import csv
import hashlib
import logging

from config import COLUMN_MAP, EXPECTED_ROWS, RAW_CSV, RAW_SHA256, ROOT, get_engine

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("load_raw")


def main() -> None:
    if not RAW_CSV.exists():
        raise SystemExit(f"Missing {RAW_CSV}. Download steps are in data/README.md")

    checksum = hashlib.sha256(RAW_CSV.read_bytes()).hexdigest()
    if checksum != RAW_SHA256:
        raise SystemExit(f"Checksum mismatch: expected {RAW_SHA256}, got {checksum}")
    log.info("checksum matches the documented source file")

    columns = ["source_row_number", *COLUMN_MAP.values()]
    copy_sql = f"COPY raw.raw_bank_marketing ({', '.join(columns)}) FROM STDIN"

    connection = get_engine().raw_connection()
    try:
        with connection.cursor() as cursor, RAW_CSV.open(newline="") as file:
            cursor.execute((ROOT / "sql/schema/01_raw.sql").read_text())
            reader = csv.reader(file, delimiter=";")
            header = next(reader)
            if header != list(COLUMN_MAP):
                raise SystemExit(f"Unexpected columns: {header}")
            with cursor.copy(copy_sql) as copy:
                # File order is time order, so the row number is kept as data.
                for row_number, row in enumerate(reader, start=1):
                    copy.write_row([row_number, *row])
            cursor.execute("SELECT count(*) FROM raw.raw_bank_marketing")
            loaded = cursor.fetchone()[0]
            if loaded != EXPECTED_ROWS:
                raise SystemExit(f"Expected {EXPECTED_ROWS} rows, loaded {loaded}")
        connection.commit()
    finally:
        connection.close()  # rolls back if commit was not reached
    log.info("loaded %s rows into raw.raw_bank_marketing", f"{loaded:,}")


if __name__ == "__main__":
    main()
