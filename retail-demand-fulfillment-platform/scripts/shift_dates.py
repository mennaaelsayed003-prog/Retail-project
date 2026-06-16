import re
import os
from datetime import datetime
import pandas as pd

PROJ_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ROOT_DIR = os.path.abspath(os.path.join(PROJ_DIR, '..'))

def shift_year_in_order_id(order_id, old_year, years_to_add):
    pattern = rf'^([A-Z]+)-{old_year}-'
    replacement = rf'\1-{old_year + years_to_add}-'
    return re.sub(pattern, replacement, str(order_id))

def shift_date_value(val, year_map):
    if pd.isna(val) or not str(val).strip():
        return val
    s = str(val).strip()
    for old_yr, add_yr in year_map.items():
        if str(old_yr) in s:
            for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%m/%d/%Y', '%m/%d/%y'):
                try:
                    dt = datetime.strptime(s, fmt)
                    dt = dt.replace(year=dt.year + add_yr)
                    return dt.strftime('%Y-%m-%d %H:%M:%S' if ' ' in s else '%Y-%m-%d')
                except ValueError:
                    continue
            break
    return val

def process_csv(filepath, date_columns, id_columns, year_map):
    encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
    df = None
    for enc in encodings:
        try:
            df = pd.read_csv(filepath, dtype=str, keep_default_na=False, encoding=enc)
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
    if df is None:
        print(f"Failed to read (encoding issue): {filepath}")
        return
    df = df.replace('', pd.NA)

    for col in date_columns:
        if col in df.columns:
            for idx, val in enumerate(df[col]):
                df.at[idx, col] = shift_date_value(val, year_map)

    for col in id_columns:
        if col in df.columns:
            for idx, val in enumerate(df[col]):
                if pd.notna(val):
                    for old_yr, add_yr in year_map.items():
                        if f'-{old_yr}-' in str(val):
                            df.at[idx, col] = shift_year_in_order_id(str(val), old_yr, add_yr)
                            break

    df.to_csv(filepath, index=False)
    print(f"Updated: {filepath}")

def subtract_one_year_from_all_dates(filepath):
    """Shift every date in the CSV back by 1 year (2025-2026 → 2024-2025)"""
    encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
    df = None
    for enc in encodings:
        try:
            df = pd.read_csv(filepath, dtype=str, keep_default_na=False, encoding=enc)
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
    if df is None:
        print(f"Failed to read (encoding issue): {filepath}")
        return

    year_pattern = re.compile(r'\b(202[56])\b')

    for col in df.columns:
        for idx, val in enumerate(df[col]):
            if pd.notna(val) and year_pattern.search(str(val)):
                s = str(val)
                for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%m/%d/%Y', '%m/%d/%y'):
                    try:
                        dt = datetime.strptime(s, fmt)
                        if dt.year in (2025, 2026):
                            dt = dt.replace(year=dt.year - 1)
                            df.at[idx, col] = dt.strftime(fmt)
                        break
                    except ValueError:
                        continue



    # Also handle Order ID column specifically
    for col in df.columns:
        if col.lower() in ('order_id', 'source_order_id', 'order id'):
            for idx, val in enumerate(df[col]):
                if pd.notna(val):
                    s = str(val)
                    s = re.sub(r'-2025-', '-2024-', s)
                    s = re.sub(r'-2026-', '-2025-', s)
                    df.at[idx, col] = s

    df.to_csv(filepath, index=False)
    print(f"Shifted back: {filepath}")

def main():
    # Each original year gets a uniform offset of +7 so it lands in 2021-2024,
    # preserving the 4-year contiguous span of the original Superstore data.
    year_map = {
        2014: 7,   # 2014 → 2021
        2015: 7,   # 2015 → 2022
        2016: 7,   # 2016 → 2023
        2017: 7,   # 2017 → 2024
        2022: 2,   # 2022 → 2024
        2023: 1,   # 2023 → 2024
        2018: 7,   # 2018 → 2025 (fallback)
    }

    files = [
        {"path": os.path.join(ROOT_DIR, "superstore_cleaned.csv"), "dates": ["order_date", "ship_date"], "ids": ["order_id"]},
        {"path": os.path.join(ROOT_DIR, "pricing_cleaned.csv"), "dates": ["event_timestamp"], "ids": ["source_order_id"]},
        {"path": os.path.join(ROOT_DIR, "data-1781167607555.csv"), "dates": ["order_date", "ship_date"], "ids": ["order_id"]},
        {"path": os.path.join(ROOT_DIR, "data-1781167593948.csv"), "dates": ["event_timestamp"], "ids": ["source_order_id"]},
        {"path": os.path.join(ROOT_DIR, "data-1781167624504.csv"), "dates": ["effective_from", "effective_to"], "ids": []},
        {"path": os.path.join(PROJ_DIR, "data/raw/superstore/superstore.csv"), "dates": ["Order Date", "Ship Date"], "ids": ["Order ID"]},
        {"path": os.path.join(PROJ_DIR, "data/raw/generated/pricing_history.csv"), "dates": ["effective_from", "effective_to"], "ids": []},
    ]

    # First pass: shift from original years to 2024-2025
    for fc in files:
        if os.path.exists(fc["path"]):
            process_csv(fc["path"], fc["dates"], fc["ids"], year_map)
        else:
            print(f"Skipping (not found): {fc['path']}")

    # Second pass: shift back from 2025-2026 to 2024-2025 (in case they were already shifted)
    for fc in files:
        if os.path.exists(fc["path"]):
            subtract_one_year_from_all_dates(fc["path"])
        else:
            print(f"Skipping (not found): {fc['path']}")

if __name__ == "__main__":
    main()
