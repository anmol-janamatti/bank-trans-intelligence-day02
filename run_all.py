"""
Runs the complete Banking Transaction Intelligence pipeline end-to-end:
  1. Generate raw sample Excel datasets
  2. Mission 01 - Clean & validate data (Python + Pandas)
  3. Mission 02 - Create SQLite DB & load cleaned data
  4. Mission 03 - Run 15 direct SQL investigation queries
  5. Mission 04 - Suspicious activity detection engine (R01-R07)
  6. Mission 05 - Build Excel monitoring dashboard
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SCRIPTS = [
    ROOT / "data" / "generate_sample_data.py",
    ROOT / "src" / "mission1_etl.py",
    ROOT / "src" / "mission2_load_db.py",
    ROOT / "src" / "mission3_investigate.py",
    ROOT / "src" / "mission4_detect.py",
    ROOT / "src" / "mission5_dashboard.py",
]

for script in SCRIPTS:
    print(f"\n>>> Running {script.relative_to(ROOT)} ...")
    res = subprocess.run([sys.executable, str(script)], check=True)

print("\nALL 5 MISSIONS COMPLETED SUCCESSFULLY!")
