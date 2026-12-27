import argparse
import sqlite3
from pathlib import Path

import pandas as pd

DB_FILE = Path(__file__).resolve().parent / "bluestock_mf.db"

RISK_MAP = {
    "Low": ["Low"],
    "Moderate": ["Moderate", "Moderately High"],
    "High": ["High", "Very High"],
}


def load_funds(db_file=DB_FILE):
    query = """
        SELECT p.amfi_code, p.scheme_name, p.fund_house, f.sub_category, p.plan, p.risk_grade,
               p.sharpe_ratio, p.return_3yr_pct, p.expense_ratio_pct, p.anomaly_flag
        FROM fact_performance p
        JOIN dim_fund f ON f.amfi_code = p.amfi_code
    """
    conn = sqlite3.connect(db_file)
    try:
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


def recommend(risk_appetite, top_n=3, include_flagged=False, funds=None):
    key = str(risk_appetite).strip().capitalize()
    if key not in RISK_MAP:
        raise ValueError(f"risk appetite must be one of {list(RISK_MAP)}, got '{risk_appetite}'")

    funds = load_funds() if funds is None else funds
    pool = funds[funds["risk_grade"].isin(RISK_MAP[key])]
    if not include_flagged:
        pool = pool[pool["anomaly_flag"] == 0]

    top = pool.sort_values("sharpe_ratio", ascending=False).head(top_n).copy()
    top.insert(0, "rank", range(1, len(top) + 1))
    columns = ["rank", "scheme_name", "fund_house", "risk_grade", "sharpe_ratio", "return_3yr_pct", "expense_ratio_pct"]
    return top[columns].reset_index(drop=True)


def print_recommendation(risk_appetite, top_n=3, include_flagged=False):
    key = str(risk_appetite).strip().capitalize()
    table = recommend(key, top_n=top_n, include_flagged=include_flagged)
    grades = ", ".join(RISK_MAP[key])
    print(f"\nTop {top_n} funds for {key} risk appetite (risk grades: {grades}), ranked by Sharpe ratio")
    print("=" * 110)
    if table.empty:
        print("No funds found for this risk appetite.")
    else:
        print(table.to_string(index=False))
    return table


def main():
    parser = argparse.ArgumentParser(description="Simple mutual fund recommender based on Sharpe ratio")
    parser.add_argument("--risk", choices=list(RISK_MAP), help="Risk appetite: Low, Moderate or High")
    parser.add_argument("--top", type=int, default=3, help="Number of funds to recommend")
    parser.add_argument("--include-flagged", action="store_true", help="Include funds flagged as anomalies during cleaning")
    args = parser.parse_args()

    risk = args.risk
    if risk is None:
        risk = input("Enter risk appetite (Low / Moderate / High): ").strip().capitalize()
        if risk not in RISK_MAP:
            raise SystemExit(f"Invalid choice '{risk}'. Use Low, Moderate or High.")
    print_recommendation(risk, top_n=args.top, include_flagged=args.include_flagged)


if __name__ == "__main__":
    main()
