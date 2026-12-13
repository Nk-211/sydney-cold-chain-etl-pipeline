"""Run the SQL in sql/analytics.sql against the warehouse and save the results.

All delivery data in this project is SYNTHETIC (see generate_data.py).
"""
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DB = ROOT / "warehouse" / "cold_chain.db"
RESULTS = ROOT / "results"


def queries() -> dict:
    text = (ROOT / "sql" / "analytics.sql").read_text(encoding="utf-8")
    parts = re.split(r"^-- name: (\w+)\s*$", text, flags=re.M)[1:]
    return dict(zip(parts[::2], parts[1::2]))


def main() -> None:
    if not DB.exists():
        raise SystemExit("Warehouse not found. Run etl_pipeline.py first.")
    RESULTS.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DB)) as con:
        for name, sql in queries().items():
            frame = pd.read_sql(sql, con)
            frame.to_csv(RESULTS / f"{name}.csv", index=False)
            print(f"\n== {name}")
            print(frame.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
