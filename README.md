# Data Cleaner (CLI)

Minimal Python CLI to clean CSV files fast.

## Features
- Drop duplicates
- Fill missing values (mean/median/mode/constant)
- Drop rows with too many missing values (threshold)
- Parse date columns
- Select/reorder columns
- Normalize numeric columns (minmax or zscore)
- Sort by column(s)

## Quick Start
```bash
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python cleaner.py sample_data.csv --drop-dupes --fill "missing=mean" --date-cols date --select date,city,temp_c,humidity --normalize temp_c --sort date -o cleaned.csv
```
