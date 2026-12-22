# Banking Transaction Intelligence System (Day 02)

A simple, end-to-end **Banking Transaction Monitoring & Suspicious Activity Investigation System** built with:
- **Python 3.12** (`pandas`, `openpyxl`, `sqlite3`)
- **SQLite** (direct SQL queries in `sql/`)
- **Excel (`.xlsx`)** for all datasets, reports, and the monitoring dashboard

## Team Members & Contributions
1. **Anmol** — Sample data generation (`data/generate_sample_data.py`) & Mission 01 ETL Pipeline (`src/mission1_etl.py`)
2. **Zaid** — Mission 02 SQLite Schema & Loader (`sql/schema.sql`, `src/mission2_load_db.py`)
3. **Apurva** — Mission 03 15 Direct SQL Investigation Queries (`sql/investigation_queries.sql`, `src/mission3_investigate.py`)
4. **Adarsh** — Mission 04 Suspicious Activity Detection Engine R01–R07 (`src/mission4_detect.py`)
5. **Srawan** — Mission 05 Excel Monitoring Dashboard (`src/mission5_dashboard.py`), Documentation (`docs/documentation.md`), & `run_all.py`

## Quick Start
```bash
pip install -r requirements.txt
python run_all.py
```

## Outputs
- Cleaned datasets: `data/cleaned/*.xlsx`
- SQLite database: `db/banking_transaction_system.db`
- Reports:
  - `reports/data_quality_report.xlsx`
  - `reports/sql_investigation_report.xlsx`
  - `reports/suspicious_activity_report.xlsx`
- Dashboard: `dashboard/banking_monitoring_dashboard.xlsx`
- Documentation (Incidents 01–07 & Q46–Q55): `docs/documentation.md`
