"""
Mission 03: Perform Banking Transaction Investigation Using SQL
- Parses and runs all 15 direct SQL queries from sql/investigation_queries.sql
- Exports every query result to its own sheet in reports/sql_investigation_report.xlsx
"""

from pathlib import Path
import re
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "banking_transaction_system.db"
SQL_PATH = ROOT / "sql" / "investigation_queries.sql"
REPORT_PATH = ROOT / "reports" / "sql_investigation_report.xlsx"


def load_queries(sql_path: Path):
    text = sql_path.read_text(encoding="utf-8")
    pattern = re.compile(r"-- \[QUERY:\s*(\w+)\]\s*\n(.*?)(?=(?:-- \[QUERY:|\Z))", re.DOTALL)
    queries = []
    for name, body in pattern.findall(text):
        sql = body.strip()
        if sql:
            queries.append((name, sql))
    return queries


def main():
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    queries = load_queries(SQL_PATH)

    conn = sqlite3.connect(DB_PATH)
    print(f"=== MISSION 03: RUNNING {len(queries)} DIRECT SQL QUERIES ===")

    summary = []
    with pd.ExcelWriter(REPORT_PATH, engine="openpyxl") as writer:
        for sheet_name, sql in queries:
            df = pd.read_sql_query(sql, conn)
            df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
            summary.append({"query": sheet_name, "rows_returned": len(df)})
            print(f"  {sheet_name:28s}: {len(df):4d} rows")

        pd.DataFrame(summary).to_excel(writer, sheet_name="Summary", index=False)

    conn.close()
    print(f"\nSQL investigation report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
