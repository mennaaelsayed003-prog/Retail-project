import os
import csv
import uuid
import random
from datetime import datetime, timedelta
from faker import Faker
from src.utils.logger import setup_logger

fake = Faker()
logger = setup_logger("stream_simulator")

OUTPUT_DIR = os.path.join(os.path.abspath(os.getcwd()), "data", "raw", "streaming")

def _generate_inventory_row(product_id):
    return {
        "inventory_id": f"INV-{str(uuid.uuid4())[:8].upper()}",
        "product_id": product_id,
        "warehouse_id": random.choice(["WH-001", "WH-002", "WH-003", "WH-004"]),
        "stock_quantity": random.randint(0, 500),
        "reorder_point": random.randint(50, 100),
        "safety_stock": random.randint(20, 50),
        "last_updated": datetime.now().isoformat(),
    }

def _generate_event_row(warehouse_id, product_id):
    event_type = random.choice(["STOCK_OUT", "STOCK_IN", "RETURN"])
    return {
        "event_id": f"EVT-{str(uuid.uuid4())[:10].upper()}",
        "product_id": product_id,
        "warehouse_id": warehouse_id,
        "event_type": event_type,
        "quantity": random.randint(1, 200),
        "event_timestamp": datetime.now().isoformat(),
        "source_order_id": f"STREAM-{random.randint(1000, 9999)}" if event_type == "STOCK_OUT" else "",
        "notes": random.choice(["Order fulfillment", "Restock", "Customer return"]),
    }

def _generate_pricing_row(product_id):
    base_price = round(random.uniform(10, 500), 2)
    return {
        "pricing_id": str(uuid.uuid4()),
        "product_id": product_id,
        "price": base_price,
        "discount": round(random.uniform(0, 0.5), 2),
        "effective_from": datetime.now().isoformat(),
        "effective_to": (datetime.now() + timedelta(days=365)).isoformat(),
        "is_current": True,
    }

STREAMING_SOURCES = {
    "orders": {
        "columns": [
            "row_id", "order_id", "order_date", "ship_date", "ship_mode",
            "customer_id", "customer_name", "segment", "country", "city",
            "state", "postal_code", "region", "product_id", "category",
            "sub_category", "product_name", "sales", "quantity", "discount", "profit"
        ]
    },
    "inventory": {
        "columns": [
            "inventory_id", "product_id", "warehouse_id", "stock_quantity",
            "reorder_point", "safety_stock", "last_updated"
        ]
    },
    "warehouse_events": {
        "columns": [
            "event_id", "product_id", "warehouse_id", "event_type",
            "quantity", "event_timestamp", "source_order_id", "notes"
        ]
    },
    "pricing_history": {
        "columns": [
            "pricing_id", "product_id", "price", "discount",
            "effective_from", "effective_to", "is_current"
        ]
    },
}


def generate_streaming_order_row(row_id_start):
    row_id = row_id_start
    while True:
        order_id = fake.bothify(text="??-????-?????")
        order_date = fake.date_between(start_date="-30d", end_date="today")
        ship_date = order_date + timedelta(days=random.randint(1, 6))
        ship_mode = random.choice(["Standard Class", "Second Class", "First Class", "Same Day"])
        customer_id = fake.bothify(text="CG-?????")
        customer_name = fake.name()
        segment = random.choice(["Consumer", "Corporate", "Home Office"])
        country = "United States"
        city = fake.city()
        state = fake.state()
        postal_code = fake.zipcode()
        region = random.choice(["East", "West", "Central", "South"])
        product_id = fake.bothify(text="TEC-PO-???????")
        category = random.choice(["Technology", "Furniture", "Office Supplies"])
        sub_category = random.choice(["Phones", "Chairs", "Paper", "Binders", "Storage", "Art"])
        product_name = fake.catch_phrase()
        sales = round(random.uniform(10, 5000), 2)
        quantity = random.randint(1, 10)
        discount = round(random.uniform(0, 0.5), 2)
        profit = round(sales * random.uniform(-0.2, 0.5), 2)

        yield {
            "row_id": row_id,
            "order_id": order_id,
            "order_date": order_date.isoformat(),
            "ship_date": ship_date.isoformat(),
            "ship_mode": ship_mode,
            "customer_id": customer_id,
            "customer_name": customer_name,
            "segment": segment,
            "country": country,
            "city": city,
            "state": state,
            "postal_code": postal_code,
            "region": region,
            "product_id": product_id,
            "category": category,
            "sub_category": sub_category,
            "product_name": product_name,
            "sales": sales,
            "quantity": quantity,
            "discount": discount,
            "profit": profit,
        }
        row_id += 1


def generate_inventory_stream_row(source_inventory):
    products = list(set(row["product_id"] for row in source_inventory))
    if not products:
        return None
    product_id = random.choice(products)
    return _generate_inventory_row(product_id)


def generate_event_stream_row(warehouse_ids, product_ids):
    warehouse_id = random.choice(warehouse_ids)
    product_id = random.choice(product_ids)
    return _generate_event_row(warehouse_id, product_id)


def generate_pricing_stream_row(product_ids):
    product_id = random.choice(product_ids)
    return _generate_pricing_row(product_id)


def write_streaming_batch(batch_id, orders_batch, inventory_data, event_data, pricing_data):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    batch_prefix = f"batch_{batch_id:04d}_{ts}"

    orders_file = os.path.join(OUTPUT_DIR, f"{batch_prefix}_orders.csv")
    if orders_batch:
        with open(orders_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=STREAMING_SOURCES["orders"]["columns"])
            writer.writeheader()
            writer.writerows(orders_batch)
        logger.info(f"Wrote {len(orders_batch)} streaming orders -> {orders_file}")

    if inventory_data:
        inv_file = os.path.join(OUTPUT_DIR, f"{batch_prefix}_inventory.csv")
        with open(inv_file, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=STREAMING_SOURCES["inventory"]["columns"])
            if f.tell() == 0:
                writer.writeheader()
            writer.writerow(inventory_data)
        logger.info(f"Streamed inventory snapshot")

    if event_data:
        ev_file = os.path.join(OUTPUT_DIR, f"{batch_prefix}_events.csv")
        with open(ev_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=STREAMING_SOURCES["warehouse_events"]["columns"])
            writer.writeheader()
            writer.writerows([event_data] if isinstance(event_data, dict) else event_data)
        logger.info(f"Streamed warehouse event")

    if pricing_data:
        pr_file = os.path.join(OUTPUT_DIR, f"{batch_prefix}_pricing.csv")
        with open(pr_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=STREAMING_SOURCES["pricing_history"]["columns"])
            writer.writeheader()
            writer.writerows([pricing_data] if isinstance(pricing_data, dict) else pricing_data)
        logger.info(f"Streamed pricing update")


def preload_static_data():
    """Load existing warehouse IDs and product IDs for realistic generation"""
    base_dir = os.path.abspath(os.getcwd())
    warehouses = []
    wh_file = os.path.join(base_dir, "data", "raw", "generated", "warehouses.csv")
    if os.path.exists(wh_file):
        with open(wh_file, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            warehouses = [r["warehouse_id"] for r in reader]

    products = []
    orders_file = os.path.join(base_dir, "data", "raw", "superstore", "superstore.csv")
    if os.path.exists(orders_file):
        with open(orders_file, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            products = list(set(r["Product ID"] for r in reader))

    if not warehouses:
        warehouses = ["WH-001", "WH-002", "WH-003", "WH-004"]
    if not products:
        products = ["TEC-PO-10000123", "FUR-CH-10000456", "OFF-PA-10000789"]

    return warehouses, products


def run_stream_simulator(batch_size=10, interval_seconds=15, max_batches=None):
    logger.info(f"Starting stream simulator: batch_size={batch_size}, interval={interval_seconds}s")
    warehouse_ids, product_ids = preload_static_data()
    if not warehouse_ids:
        warehouse_ids = ["WH-001", "WH-002", "WH-003", "WH-004"]
    if not product_ids:
        product_ids = ["TEC-PO-10000123", "FUR-CH-10000456", "OFF-PA-10000789"]

    batch_id = 0
    order_gen = generate_streaming_order_row(100000)

    try:
        while True:
            if max_batches and batch_id >= max_batches:
                logger.info(f"Reached max batches ({max_batches}). Stopping simulator.")
                break

            orders_batch = [next(order_gen) for _ in range(batch_size)]
            inv_row = generate_inventory_stream_row([{"product_id": p} for p in product_ids])
            ev_row = generate_event_stream_row(warehouse_ids, product_ids)
            pr_row = generate_pricing_stream_row(product_ids)

            write_streaming_batch(batch_id, orders_batch, inv_row, ev_row, pr_row)
            batch_id += 1

            import time
            time.sleep(interval_seconds)

    except KeyboardInterrupt:
        logger.info("Stream simulator stopped by user.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=5)
    parser.add_argument("--interval", type=int, default=10)
    parser.add_argument("--max-batches", type=int, default=None)
    args = parser.parse_args()
    run_stream_simulator(args.batch_size, args.interval, args.max_batches)
