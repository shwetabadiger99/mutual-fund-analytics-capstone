import re
import sqlite3
from pathlib import Path

import pandas as pd

DB_FILE = Path("bluestock_mf.db")
QUERY_FILE = Path("sql/queries.sql")

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 30)
pd.set_option("display.max_rows", 40)


def main():
    queries = [q.strip() for q in re.split(r";\s*\n", QUERY_FILE.read_text(encoding="utf-8")) if q.strip()]
    conn = sqlite3.connect(DB_FILE)
    for i, q in enumerate(queries, start=1):
        df = pd.read_sql_query(q, conn)
        print(f"\nQuery {i}  ({len(df)} rows)")
        print("-" * 80)
        print(df.head(15).to_string(index=False))
    conn.close()
    print(f"\nExecuted {len(queries)} queries")


if __name__ == "__main__":
    main()
