import pandas as pd
from faker import Faker
import os
import uuid
from datetime import datetime

fake = Faker()

def generate_warehouses(n=5):
    regions = ['East', 'West', 'Central', 'South']
    data = []
    for _ in range(n):
        region = fake.random_element(regions)
        data.append({
            'warehouse_id': f"WH-{str(uuid.uuid4())[:8].upper()}",
            'warehouse_name': f"{region} Fulfillment Center {fake.city()}",
            'region': region,
            'city': fake.city(),
            'capacity': fake.random_int(min=5000, max=20000),
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
    return pd.DataFrame(data)

if __name__ == "__main__":
    df = generate_warehouses()
    os.makedirs('data/raw/generated', exist_ok=True)
    df.to_csv('data/raw/generated/warehouses.csv', index=False)
    print("Generated warehouses.csv")
