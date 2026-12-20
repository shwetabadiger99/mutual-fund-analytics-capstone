from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, event, text

PROCESSED_DIR = Path("data/processed")
SCHEMA_FILE = Path("sql/schema.sql")
DB_FILE = Path("bluestock_mf.db")

MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

LOAD_PLAN = [
    ("dim_fund", "fund_master_clean.csv", None),
    ("fact_nav", "nav_history_clean.csv", "date"),
    ("fact_transactions", "investor_transactions_clean.csv", "transaction_date"),
    ("fact_performance", "scheme_performance_clean.csv", None),
    ("fact_aum", "aum_by_fund_house_clean.csv", "date"),
    ("fact_sip_inflows", "monthly_sip_inflows_clean.csv", "month"),
    ("fact_category_inflows", "category_inflows_clean.csv", "month"),
    ("fact_folio_count", "industry_folio_count_clean.csv", "month"),
    ("fact_holdings", "portfolio_holdings_clean.csv", "portfolio_date"),
    ("fact_benchmark", "benchmark_indices_clean.csv", "date"),
]


def build_dim_date(start="2022-01-01", end="2026-12-31"):
    d = pd.DataFrame({"full_date": pd.date_range(start, end, freq="D")})
    d["date_key"] = d["full_date"].dt.strftime("%Y%m%d").astype(int)
    d["year"] = d["full_date"].dt.year
    d["quarter"] = d["full_date"].dt.quarter
    d["month"] = d["full_date"].dt.month
    d["month_name"] = d["month"].map(lambda m: MONTH_NAMES[m - 1])
    d["day"] = d["full_date"].dt.day
    d["day_of_week_num"] = d["full_date"].dt.dayofweek + 1
    d["day_of_week"] = d["full_date"].dt.dayofweek.map(lambda i: DAY_NAMES[i])
    d["is_weekend"] = (d["full_date"].dt.dayofweek >= 5).astype(int)
    d["is_month_end"] = d["full_date"].dt.is_month_end.astype(int)
    fy_start = d["year"].where(d["month"] >= 4, d["year"] - 1)
    d["financial_year"] = "FY" + fy_start.astype(str) + "-" + (fy_start + 1).astype(str).str[-2:]
    d["full_date"] = d["full_date"].dt.strftime("%Y-%m-%d")
    return d[["date_key", "full_date", "year", "quarter", "month", "month_name", "day",
              "day_of_week_num", "day_of_week", "is_weekend", "is_month_end", "financial_year"]]


def add_date_key(df, date_col):
    df = df.copy()
    df["date_key"] = pd.to_datetime(df[date_col]).dt.strftime("%Y%m%d").astype(int)
    return df.drop(columns=[date_col])


def main():
    if DB_FILE.exists():
        DB_FILE.unlink()

    engine = create_engine(f"sqlite:///{DB_FILE}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys = ON")

    raw = engine.raw_connection()
    try:
        raw.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
        raw.commit()
    finally:
        raw.close()
    print("Schema created from", SCHEMA_FILE)

    dim_date = build_dim_date()
    with engine.begin() as conn:
        dim_date.to_sql("dim_date", conn, if_exists="append", index=False)
    print(f"dim_date loaded: {len(dim_date):,} rows")

    results = [("dim_date", len(dim_date), len(dim_date))]
    for table, csv_name, date_col in LOAD_PLAN:
        df = pd.read_csv(PROCESSED_DIR / csv_name)
        csv_rows = len(df)
        if date_col:
            df = add_date_key(df, date_col)
        with engine.begin() as conn:
            df.to_sql(table, conn, if_exists="append", index=False, chunksize=5000)
            db_rows = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
        results.append((table, csv_rows, db_rows))
        print(f"{table} loaded: {db_rows:,} rows")

    print("\nRow count verification (cleaned CSV vs SQLite)")
    print(f"{'table':<24}{'csv_rows':>10}{'db_rows':>10}  status")
    ok = True
    for table, csv_rows, db_rows in results:
        status = "MATCH" if csv_rows == db_rows else "MISMATCH"
        ok &= csv_rows == db_rows
        print(f"{table:<24}{csv_rows:>10,}{db_rows:>10,}  {status}")

    with engine.connect() as conn:
        violations = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
    print("\nForeign key violations:", len(violations))
    print("RESULT:", "PASS" if ok and not violations else "FAIL")


if __name__ == "__main__":
    main()
