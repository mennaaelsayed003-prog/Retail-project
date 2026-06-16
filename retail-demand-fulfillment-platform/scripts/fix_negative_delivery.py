import pandas as pd
import re
import os

PROJ_DIR = r'C:\Users\Admin\Desktop\Retail_open\retail-demand-fulfillment-platform'
CSV_PATH = os.path.join(PROJ_DIR, 'data/raw/superstore/superstore.csv')

print('=== Loading transformed CSV ===')
df = pd.read_csv(CSV_PATH, dtype={'Postal Code': str}, encoding='latin1')

# Check dates
order_dates = pd.to_datetime(df['Order Date'], format='%m/%d/%Y')
ship_dates = pd.to_datetime(df['Ship Date'], format='%m/%d/%Y')

# Find rows where ship_date < order_date
bad = ship_dates < order_dates
print(f'Rows with ship_date < order_date: {bad.sum()}')

if bad.sum() > 0:
    print('\nSample bad rows:')
    for idx in df[bad].head(10).index:
        print(f'  Row {idx}: order={order_dates[idx]}, ship={ship_dates[idx]}')
    
    # These have ship_date in 2018 (not shifted because 2018 not in year_map)
    # Fix: add 10 years to ALL ship dates that are still in 2018
    print('\nFixing ship dates still in 2018...')
    ship_dates_fixed = ship_dates.copy()
    for idx in df[bad].index:
        sd = ship_dates[idx]
        if sd.year == 2018:
            ship_dates_fixed[idx] = sd.replace(year=sd.year + 8)
    
    # Verify fix
    still_bad = ship_dates_fixed < order_dates
    print(f'Rows still bad after fix: {still_bad.sum()}')
    
    # Update CSV
    df['Ship Date'] = ship_dates_fixed.dt.strftime('%m/%d/%Y')
    
    # Also fix Order IDs - some might have -2018- in them
    print('Fixing Order IDs with -2018-...')
    df['Order ID'] = df['Order ID'].str.replace('-2018-', '-2026-')
    
    df.to_csv(CSV_PATH, index=False, encoding='utf-8')
    print('Saved fixed CSV')

# Final verification
print('\n=== Final verification ===')
df2 = pd.read_csv(CSV_PATH, dtype={'Postal Code': str}, encoding='latin1')
od = pd.to_datetime(df2['Order Date'], format='%m/%d/%Y')
sd = pd.to_datetime(df2['Ship Date'], format='%m/%d/%Y')
print(f'Order dates: {od.min()} -> {od.max()}')
print(f'Ship dates: {sd.min()} -> {sd.max()}')
print(f'Negative delivery: {(sd < od).sum()}')
print(f'Delivery days: min={(sd - od).dt.days.min()}, max={(sd - od).dt.days.max()}')
