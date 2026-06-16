import pandas as pd
import os
import random
from datetime import datetime, timedelta

random.seed(42)

GEN_DIR = r'C:\Users\Admin\Desktop\Retail_open\retail-demand-fulfillment-platform\data\raw\generated'

YEAR_OFFSET = 8

def shift_date_str(val, fmt='%m/%d/%Y'):
    dt = pd.to_datetime(val, format=fmt)
    return dt.replace(year=dt.year + YEAR_OFFSET).strftime(fmt)

def shift_full_datetime(val):
    """Shift dates in 'YYYY-MM-DD HH:MM:SS' format"""
    dt = pd.to_datetime(val)
    return dt.replace(year=dt.year + YEAR_OFFSET)

def random_date_in_range(start, end):
    return start + timedelta(days=random.randint(0, (end - start).days))

print('=== Fixing warehouses.csv ===')
df_wh = pd.read_csv(os.path.join(GEN_DIR, 'warehouses.csv'))
print(f'  Before: created_at range = {df_wh["created_at"].min()} -> {df_wh["created_at"].max()}')
start = datetime(2022, 1, 1)
end = datetime(2025, 12, 31)
df_wh['created_at'] = [random_date_in_range(start, end).strftime('%Y-%m-%d %H:%M:%S') for _ in range(len(df_wh))]
print(f'  After: created_at range = {df_wh["created_at"].min()} -> {df_wh["created_at"].max()}')
df_wh.to_csv(os.path.join(GEN_DIR, 'warehouses.csv'), index=False)
print('  Saved.')

print()
print('=== Fixing inventory.csv ===')
df_inv = pd.read_csv(os.path.join(GEN_DIR, 'inventory.csv'))
print(f'  Before: last_updated range = {df_inv["last_updated"].min()} -> {df_inv["last_updated"].max()}')
df_inv['last_updated'] = [random_date_in_range(start, end).strftime('%Y-%m-%d %H:%M:%S') for _ in range(len(df_inv))]
print(f'  After: last_updated range = {df_inv["last_updated"].min()} -> {df_inv["last_updated"].max()}')
df_inv.to_csv(os.path.join(GEN_DIR, 'inventory.csv'), index=False)
print('  Saved.')

print()
print('=== Fixing warehouse_events.csv ===')
df_evt = pd.read_csv(os.path.join(GEN_DIR, 'warehouse_events.csv'))
print(f'  Before: {len(df_evt)} rows')
print(f'  Sample event_timestamp: {df_evt["event_timestamp"].iloc[0]}')

def shift_event_ts(val):
    dt = pd.to_datetime(val)
    year = dt.year
    if year in [2014, 2015, 2016, 2017]:
        dt = dt.replace(year=year + YEAR_OFFSET)
    elif year == 2018:
        # These are returns from Dec 2017 orders spilling into Jan 2018
        dt = dt.replace(year=year + YEAR_OFFSET)  # 2018+8=2026
    elif year > 2025:
        # Dates from datetime.now() or other out-of-range sources:
        # randomize into our data range
        days = random.randint(0, (datetime(2025,12,31) - datetime(2022,1,1)).days)
        dt = datetime(2022, 1, 1) + timedelta(days=days)
    return dt.strftime('%m/%d/%Y')

df_evt['event_timestamp'] = df_evt['event_timestamp'].apply(shift_event_ts)

def shift_source_order_id(val):
    if pd.isna(val):
        return val
    val = str(val)
    for old_yr in [2014, 2015, 2016, 2017]:
        new_yr = old_yr + YEAR_OFFSET
        val = val.replace(f'-{old_yr}-', f'-{new_yr}-')
    return val

df_evt['source_order_id'] = df_evt['source_order_id'].apply(shift_source_order_id)

print(f'  After sample event_timestamp: {df_evt["event_timestamp"].iloc[0]}')
print(f'  After sample source_order_id: {df_evt["source_order_id"].iloc[0]}')
df_evt.to_csv(os.path.join(GEN_DIR, 'warehouse_events.csv'), index=False)
print('  Saved.')

print()
print('=== Fixing pricing_history.csv ===')
df_pr = pd.read_csv(os.path.join(GEN_DIR, 'pricing_history.csv'))
print(f'  Before effective_from range: {df_pr["effective_from"].min()} -> {df_pr["effective_from"].max()}')
# Pricing history already has 2024-2025 dates, within our range, so no shift needed
print('  Dates already within 2022-2025 range, no shift needed.')
print(f'  Rows: {len(df_pr)}')

print()
print('=== Verifying all CSVs ===')
for f in ['warehouses.csv', 'inventory.csv', 'warehouse_events.csv', 'pricing_history.csv']:
    df = pd.read_csv(os.path.join(GEN_DIR, f))
    print(f'  {f}: {len(df)} rows')
print('Done.')
