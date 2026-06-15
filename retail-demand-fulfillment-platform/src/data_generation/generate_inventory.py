import os
import uuid
import random
from datetime import datetime

from src.utils.csv_utils import safe_read_csv

import pandas as pd

def generate_inventory(superstore_path, warehouses_path):
    # Load products from superstore
    df_superstore = safe_read_csv(superstore_path)
    product_ids = df_superstore['Product ID'].unique()
    
    # Load warehouses
    df_warehouses = safe_read_csv(warehouses_path)
    warehouse_ids = df_warehouses['warehouse_id'].unique()
    
    inventory_data = []
    
    for pid in product_ids:
        # Each product is in 1-3 random warehouses
        assigned_warehouses = random.sample(list(warehouse_ids), k=random.randint(1, 3))
        for wid in assigned_warehouses:
            stock = random.randint(0, 500)
            reorder = random.randint(50, 100)
            safety = random.randint(20, 50)
            inventory_data.append({
                'inventory_id': f"INV-{str(uuid.uuid4())[:8].upper()}",
                'product_id': pid,
                'warehouse_id': wid,
                'stock_quantity': stock,
                'reorder_point': reorder,
                'safety_stock': safety,
                'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            
    return pd.DataFrame(inventory_data)

if __name__ == "__main__":
    superstore_path = 'data/raw/superstore/superstore.csv'
    warehouses_path = 'data/raw/generated/warehouses.csv'
    if os.path.exists(superstore_path) and os.path.exists(warehouses_path):
        df = generate_inventory(superstore_path, warehouses_path)
        df.to_csv('data/raw/generated/inventory.csv', index=False)
        print("Generated inventory.csv")
    else:
        print("Required files not found for inventory generation.")
