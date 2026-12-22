"""
Mission 05: Banking Monitoring Dashboard (Excel .xlsx)
Creates dashboard/banking_monitoring_dashboard.xlsx containing:
  - Dashboard sheet: KPI cards (Items 36-37, 42-43) + native Excel charts (Items 38-41, 44-45)
  - Summary_Tables sheet: Backing tables for all charts
  - Transactions_Data sheet: Filterable detail data (date, branch, mode, risk category)
  - Suspicious_Alerts sheet: Filterable alert log
"""

from pathlib import Path
import sqlite3
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "banking_transaction_system.db"
ALERTS_PATH = ROOT / "reports" / "suspicious_activity_report.xlsx"
DASHBOARD_PATH = ROOT / "dashboard" / "banking_monitoring_dashboard.xlsx"


def style_kpi(ws, start_col, title, value, num_fmt=None, color="1F4E79"):
    c1 = ws.cell(row=4, column=start_col, value=title)
    c2 = ws.cell(row=5, column=start_col, value=value)
    c1.font = Font(bold=True, size=10, color="FFFFFF")
    c1.fill = PatternFill("solid", fgColor=color)
    c1.alignment = Alignment(horizontal="center", vertical="center")
    c2.font = Font(bold=True, size=15, color=color)
    c2.fill = PatternFill("solid", fgColor="EDF2F8")
    c2.alignment = Alignment(horizontal="center", vertical="center")
    if num_fmt:
        c2.number_format = num_fmt
    thin = Side(border_style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    c1.border = border
    c2.border = border


def write_df(ws, df, start_row=1, start_col=1, header_color="1F4E79"):
    fill = PatternFill("solid", fgColor=header_color)
    font = Font(bold=True, color="FFFFFF")
    for r_idx, row in enumerate(dataframe_to_rows(df, index=False, header=True), start=start_row):
        for c_idx, val in enumerate(row, start=start_col):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            if r_idx == start_row:
                cell.fill = fill
                cell.font = font
                cell.alignment = Alignment(horizontal="center")
    return start_row, start_row + len(df)


def main():
    DASHBOARD_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    # KPI values (Items 36, 37, 42)
    kpis = pd.read_sql_query("""
        SELECT
            COUNT(*) AS total_tx,
            ROUND(SUM(CASE WHEN transaction_type = 'Debit' THEN transaction_amount ELSE 0 END), 2) AS total_debit,
            ROUND(SUM(CASE WHEN transaction_type = 'Credit' THEN transaction_amount ELSE 0 END), 2) AS total_credit,
            SUM(CASE WHEN transaction_status = 'Failed' THEN 1 ELSE 0 END) AS failed_tx
        FROM Transactions
    """, conn).iloc[0]

    daily = pd.read_sql_query("""
        SELECT transaction_date, COUNT(*) AS tx_count,
               ROUND(SUM(transaction_amount), 2) AS total_amount
        FROM Transactions
        GROUP BY transaction_date
        ORDER BY transaction_date
    """, conn)

    monthly = pd.read_sql_query("""
        SELECT strftime('%Y-%m', transaction_date) AS year_month,
               COUNT(*) AS tx_count,
               ROUND(SUM(CASE WHEN transaction_type = 'Debit' THEN transaction_amount ELSE 0 END), 2) AS debit_amount,
               ROUND(SUM(CASE WHEN transaction_type = 'Credit' THEN transaction_amount ELSE 0 END), 2) AS credit_amount
        FROM Transactions
        GROUP BY year_month
        ORDER BY year_month
    """, conn)

    top10 = pd.read_sql_query("""
        SELECT account_id, COUNT(*) AS tx_count
        FROM Transactions
        GROUP BY account_id
        ORDER BY tx_count DESC
        LIMIT 10
    """, conn)

    modes = pd.read_sql_query("""
        SELECT transaction_mode, COUNT(*) AS tx_count,
               ROUND(SUM(transaction_amount), 2) AS total_amount
        FROM Transactions
        GROUP BY transaction_mode
        ORDER BY tx_count DESC
    """, conn)

    branches = pd.read_sql_query("""
        SELECT a.branch_name, COUNT(t.transaction_id) AS tx_count,
               ROUND(SUM(t.transaction_amount), 2) AS total_amount
        FROM Transactions t
        JOIN Accounts a ON t.account_id = a.account_id
        GROUP BY a.branch_name
        ORDER BY tx_count DESC
    """, conn)

    tx_detail = pd.read_sql_query("""
        SELECT t.transaction_id, t.account_id, a.branch_name, a.account_status,
               t.transaction_date, t.transaction_time, t.transaction_type,
               t.transaction_amount, t.transaction_mode, t.merchant_name,
               t.transaction_location, t.transaction_status
        FROM Transactions t
        JOIN Accounts a ON t.account_id = a.account_id
        ORDER BY t.transaction_date DESC, t.transaction_time DESC
    """, conn)
    conn.close()

    alerts_df = pd.read_excel(ALERTS_PATH, sheet_name="Suspicious_Alerts")
    suspicious_count = int(alerts_df["transaction_id"].nunique()) if not alerts_df.empty else 0

    # Map highest risk category per transaction onto Transactions_Data (for filtering!)
    risk_rank = {"High Risk": 3, "Medium Risk": 2, "Low Risk": 1}
    if not alerts_df.empty:
        alerts_df["_rank"] = alerts_df["risk_category"].map(risk_rank).fillna(0)
        top_risk = (
            alerts_df.sort_values("_rank", ascending=False)
            .drop_duplicates("transaction_id")[["transaction_id", "risk_category"]]
        )
        tx_detail = tx_detail.merge(top_risk, on="transaction_id", how="left")
        tx_detail["risk_category"] = tx_detail["risk_category"].fillna("Normal")
        risk_dist = alerts_df.groupby("risk_category").size().reset_index(name="alert_count")
        alerts_df = alerts_df.drop(columns=["_rank"])
    else:
        tx_detail["risk_category"] = "Normal"
        risk_dist = pd.DataFrame(columns=["risk_category", "alert_count"])

    # Create workbook
    wb = Workbook()
    ws_dash = wb.active
    ws_dash.title = "Dashboard"
    ws_sum = wb.create_sheet("Summary_Tables")
    ws_tx = wb.create_sheet("Transactions_Data")
    ws_alerts = wb.create_sheet("Suspicious_Alerts")

    # Dashboard Title
    ws_dash.merge_cells("A1:K2")
    title_cell = ws_dash["A1"]
    title_cell.value = "BANKING TRANSACTION INTELLIGENCE DASHBOARD"
    title_cell.font = Font(bold=True, size=18, color="FFFFFF")
    title_cell.fill = PatternFill("solid", fgColor="1F4E79")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")

    # KPI Row (Items 36, 37, 42, 43)
    style_kpi(ws_dash, 1, "Total Transactions", int(kpis["total_tx"]), "#,##0", "1F4E79")
    style_kpi(ws_dash, 3, "Total Debit Amount", float(kpis["total_debit"]), "#,##0.00", "2E75B6")
    style_kpi(ws_dash, 5, "Total Credit Amount", float(kpis["total_credit"]), "#,##0.00", "548235")
    style_kpi(ws_dash, 7, "Failed Transactions", int(kpis["failed_tx"]), "#,##0", "C55A11")
    style_kpi(ws_dash, 9, "Suspicious Tx Alerts", suspicious_count, "#,##0", "C00000")

    for col_letter in ["A", "C", "E", "G", "I"]:
        ws_dash.column_dimensions[col_letter].width = 22
    for col_letter in ["B", "D", "F", "H", "J"]:
        ws_dash.column_dimensions[col_letter].width = 4
    ws_dash.row_dimensions[4].height = 24
    ws_dash.row_dimensions[5].height = 30

    ws_dash["A7"] = "Tip: Use Excel AutoFilters on the 'Transactions_Data' and 'Suspicious_Alerts' sheets to filter by Date, Branch, Mode, or Risk Category."
    ws_dash["A7"].font = Font(italic=True, size=9, color="595959")

    # Write Summary Tables cleanly (spaced across columns)
    d_start, d_end = write_df(ws_sum, daily, 1, 1)
    m_start, m_end = write_df(ws_sum, monthly, 1, 5)
    t_start, t_end = write_df(ws_sum, top10, 1, 10)
    md_start, md_end = write_df(ws_sum, modes, 1, 13)
    r_start, r_end = write_df(ws_sum, risk_dist, 1, 17)
    b_start, b_end = write_df(ws_sum, branches, 1, 20)

    # Chart 1: Daily Transaction Trend (Item 38)
    ch_daily = LineChart()
    ch_daily.title = "Daily Transaction Count"
    ch_daily.y_axis.title = "Transactions"
    ch_daily.style = 10
    data = Reference(ws_sum, min_col=2, min_row=d_start, max_row=d_end)
    cats = Reference(ws_sum, min_col=1, min_row=d_start + 1, max_row=d_end)
    ch_daily.add_data(data, titles_from_data=True)
    ch_daily.set_categories(cats)
    ch_daily.width = 18
    ch_daily.height = 9
    ws_dash.add_chart(ch_daily, "A9")

    # Chart 2: Monthly Debit vs Credit Trends (Item 39)
    ch_monthly = BarChart()
    ch_monthly.title = "Monthly Debit vs Credit"
    ch_monthly.y_axis.title = "Amount"
    ch_monthly.style = 10
    data = Reference(ws_sum, min_col=7, max_col=8, min_row=m_start, max_row=m_end)
    cats = Reference(ws_sum, min_col=5, min_row=m_start + 1, max_row=m_end)
    ch_monthly.add_data(data, titles_from_data=True)
    ch_monthly.set_categories(cats)
    ch_monthly.width = 16
    ch_monthly.height = 9
    ws_dash.add_chart(ch_monthly, "G9")

    # Chart 3: Top 10 Active Accounts (Item 40)
    ch_top10 = BarChart()
    ch_top10.title = "Top 10 Active Accounts"
    ch_top10.y_axis.title = "Tx Count"
    data = Reference(ws_sum, min_col=11, min_row=t_start, max_row=t_end)
    cats = Reference(ws_sum, min_col=10, min_row=t_start + 1, max_row=t_end)
    ch_top10.add_data(data, titles_from_data=True)
    ch_top10.set_categories(cats)
    ch_top10.width = 18
    ch_top10.height = 9
    ws_dash.add_chart(ch_top10, "A27")

    # Chart 4: Transaction Mode Analysis (Item 41)
    ch_modes = BarChart()
    ch_modes.title = "Transaction Mode Analysis"
    ch_modes.y_axis.title = "Tx Count"
    data = Reference(ws_sum, min_col=14, min_row=md_start, max_row=md_end)
    cats = Reference(ws_sum, min_col=13, min_row=md_start + 1, max_row=md_end)
    ch_modes.add_data(data, titles_from_data=True)
    ch_modes.set_categories(cats)
    ch_modes.width = 16
    ch_modes.height = 9
    ws_dash.add_chart(ch_modes, "G27")

    # Chart 5: Risk Category Distribution (Item 44)
    if not risk_dist.empty:
        ch_risk = PieChart()
        ch_risk.title = "Risk Category Distribution"
        data = Reference(ws_sum, min_col=18, min_row=r_start, max_row=r_end)
        cats = Reference(ws_sum, min_col=17, min_row=r_start + 1, max_row=r_end)
        ch_risk.add_data(data, titles_from_data=True)
        ch_risk.set_categories(cats)
        ch_risk.width = 16
        ch_risk.height = 9
        ws_dash.add_chart(ch_risk, "A45")

    # Chart 6: Branch-wise Transaction Activity (Item 45)
    ch_branch = BarChart()
    ch_branch.title = "Branch-wise Transaction Activity"
    ch_branch.y_axis.title = "Tx Count"
    data = Reference(ws_sum, min_col=21, min_row=b_start, max_row=b_end)
    cats = Reference(ws_sum, min_col=20, min_row=b_start + 1, max_row=b_end)
    ch_branch.add_data(data, titles_from_data=True)
    ch_branch.set_categories(cats)
    ch_branch.width = 18
    ch_branch.height = 9
    ws_dash.add_chart(ch_branch, "G45")

    # Populate filterable detail sheets
    write_df(ws_tx, tx_detail, 1, 1)
    ws_tx.auto_filter.ref = ws_tx.dimensions
    ws_tx.freeze_panes = "A2"

    write_df(ws_alerts, alerts_df, 1, 1, header_color="C00000")
    ws_alerts.auto_filter.ref = ws_alerts.dimensions
    ws_alerts.freeze_panes = "A2"

    wb.save(DASHBOARD_PATH)
    print("=== MISSION 05 COMPLETE: EXCEL DASHBOARD GENERATED ===")
    print(f"Dashboard saved to: {DASHBOARD_PATH}")


if __name__ == "__main__":
    main()
