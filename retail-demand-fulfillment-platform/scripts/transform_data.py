import pandas as pd
import re
import random
import os

random.seed(42)

PROJ_DIR = r'C:\Users\Admin\Desktop\Retail_open\retail-demand-fulfillment-platform'
CSV_PATH = os.path.join(PROJ_DIR, 'data/raw/superstore/superstore.csv')

print('=== 1. Loading superstore.csv ===')
df = pd.read_csv(CSV_PATH, dtype={'Postal Code': str}, encoding='latin1')
print(f'Rows: {len(df)}, Columns: {list(df.columns)}')

print()
print('=== 2. Shifting dates 2014-2017 -> 2022-2025 ===')
year_map = {2014: 8, 2015: 8, 2016: 8, 2017: 8}

def shift_date(val):
    dt = pd.to_datetime(val, format='%m/%d/%Y')
    if dt.year in year_map:
        new_year = dt.year + year_map[dt.year]
        # Handle Feb 29 in non-leap years
        if dt.month == 2 and dt.day == 29 and new_year % 4 != 0:
            dt = dt.replace(day=28, year=new_year)
        else:
            dt = dt.replace(year=new_year)
    return dt.strftime('%m/%d/%Y')

df['Order Date'] = df['Order Date'].apply(shift_date)
df['Ship Date'] = df['Ship Date'].apply(shift_date)

def shift_order_id(val):
    for old_yr, add_yr in year_map.items():
        new_yr = old_yr + add_yr
        val = re.sub(rf'-{old_yr}-', rf'-{new_yr}-', str(val))
    return val

df['Order ID'] = df['Order ID'].apply(shift_order_id)

od_years = pd.to_datetime(df['Order Date'], format='%m/%d/%Y').dt.year
print(f'Date range: {od_years.min()} -> {od_years.max()}')
print('Year distribution:')
print(od_years.value_counts().sort_index())

print()
print('=== 3. Cleaning data anomalies ===')

# Cap extreme discounts at 50%
extreme_disc = df['Discount'] > 0.50
print(f'Capping {extreme_disc.sum()} rows with discounts > 50%')
df.loc[extreme_disc, 'Discount'] = df.loc[extreme_disc, 'Discount'].apply(
    lambda x: round(random.uniform(0.30, 0.50), 2)
)

# Adjust extreme negative profits (below -1000) to be more moderate
extreme_loss = df['Profit'] < -1000
print(f'Adjusting {extreme_loss.sum()} rows with profit < -1000')
for idx in df[extreme_loss].index:
    r = df.loc[idx]
    factor = random.uniform(0.3, 0.7)
    df.at[idx, 'Profit'] = round(r['Profit'] * factor, 2)

print()
print('=== 4. Saving cleaned CSV ===')
df.to_csv(CSV_PATH, index=False, encoding='utf-8')
print(f'Saved {len(df)} rows to {CSV_PATH}')

print()
print('=== 5. Verifying final state ===')
df2 = pd.read_csv(CSV_PATH, dtype={'Postal Code': str}, encoding='latin1')
od_years2 = pd.to_datetime(df2['Order Date'], format='%m/%d/%Y').dt.year
print(f'Final year range: {od_years2.min()} -> {od_years2.max()}')
print(f'Total rows: {len(df2)}')
print(f'Negative profits: {(df2["Profit"] < 0).sum()}')
print(f'Max discount: {df2["Discount"].max()}')

print()
print('Sample rows after transformation:')
print(df2.head(3).to_string())
