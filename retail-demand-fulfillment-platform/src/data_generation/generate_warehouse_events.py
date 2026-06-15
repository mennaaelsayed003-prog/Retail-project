import os
import uuid
import random
from datetime import datetime, timedelta

from src.utils.csv_utils import safe_read_csv

import pandas as pd

def generate_warehouse_events(superstore_path, inventory_path):
    df_superstore = safe_read_csv(superstore_path)
    df_inventory = safe_read_csv(inventory_path)
    
    # Map product to warehouse
    prod_wh_map = df_inventory.groupby('product_id')['warehouse_id'].apply(list).to_dict()
    
    events = []
    
    # 1. STOCK_OUT from Orders
    for _, row in df_superstore.iterrows():
        pid = row['Product ID']
        oid = row['Order ID']
        qty = row['Quantity']
        ts = row['Order Date']
        
        if pid in prod_wh_map:
            wid = random.choice(prod_wh_map[pid])
            events.append({
                'event_id': f"EVT-{str(uuid.uuid4())[:10].upper()}",
                'product_id': pid,
                'warehouse_id': wid,
                'event_type': 'STOCK_OUT',
                'quantity': qty,
                'event_timestamp': ts,
                'source_order_id': oid,
                'notes': 'Order fulfillment'
            })
            
            # 5% chance of RETURN
            if random.random() < 0.05:
                # Return happens 1-10 days after order
                return_date = (pd.to_datetime(ts) + timedelta(days=random.randint(1, 10))).strftime('%Y-%m-%d')
                events.append({
                    'event_id': f"EVT-{str(uuid.uuid4())[:10].upper()}",
                    'product_id': pid,
                    'warehouse_id': wid,
                    'event_type': 'RETURN',
                    'quantity': qty,
                    'event_timestamp': return_date,
                    'source_order_id': oid,
                    'notes': 'Customer return'
                })

    # 2. Random STOCK_IN (Replenishment)
    for _ in range(500):
        row = df_inventory.sample(1).iloc[0]
        events.append({
            'event_id': f"EVT-{str(uuid.uuid4())[:10].upper()}",
            'product_id': row['product_id'],
            'warehouse_id': row['warehouse_id'],
            'event_type': 'STOCK_IN',
            'quantity': random.randint(50, 200),
            'event_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'source_order_id': None,
            'notes': 'Restock'
        })

    return pd.DataFrame(events)

if __name__ == "__main__":
    superstore_path = 'data/raw/superstore/superstore.csv'
    inventory_path = 'data/raw/generated/inventory.csv'
    if os.path.exists(superstore_path) and os.path.exists(inventory_path):
        df = generate_warehouse_events(superstore_path, inventory_path)
        df.to_csv('data/raw/generated/warehouse_events.csv', index=False)
        print("Generated warehouse_events.csv")
    else:
        print("Required files not found for event generation.")
