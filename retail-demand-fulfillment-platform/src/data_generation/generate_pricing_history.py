import os
import uuid
import random
from datetime import datetime, timedelta

from src.utils.csv_utils import safe_read_csv

import pandas as pd


def generate_pricing_history(superstore_path):
    df_superstore = safe_read_csv(superstore_path)
    # Get base price from sales/quantity (approx)
    df_superstore['base_price'] = df_superstore['Sales'] / df_superstore['Quantity']
    products = df_superstore[['Product ID', 'base_price']].drop_duplicates('Product ID')
    
    pricing_data = []
    
    for _, row in products.iterrows():
        pid = row['Product ID']
        base_price = row['base_price']
        
        # Current price
        pricing_data.append({
            'pricing_id': str(uuid.uuid4()),
            'product_id': pid,
            'price': base_price,
            'discount': 0.0,
            'effective_from': '2025-01-01 00:00:00',
            'effective_to': None,
            'is_current': True
        })
        
        # Historical price (one previous)
        pricing_data.append({
            'pricing_id': str(uuid.uuid4()),
            'product_id': pid,
            'price': base_price * 1.1,
            'discount': 0.1,
            'effective_from': '2024-01-01 00:00:00',
            'effective_to': '2024-12-31 23:59:59',
            'is_current': False
        })
        
    return pd.DataFrame(pricing_data)

if __name__ == "__main__":
    superstore_path = 'data/raw/superstore/superstore.csv'
    if os.path.exists(superstore_path):
        df = generate_pricing_history(superstore_path)
        df.to_csv('data/raw/generated/pricing_history.csv', index=False)
        print("Generated pricing_history.csv")
    else:
        print("Superstore file not found for pricing generation.")
