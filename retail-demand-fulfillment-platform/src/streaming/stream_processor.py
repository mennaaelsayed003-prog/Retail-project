import os
import glob
import shutil
from datetime import datetime
import pandas as pd
from src.streaming.watermark_manager import WatermarkManager
from src.utils.logger import setup_logger

logger = setup_logger("stream_processor")

PROCESSED_DIR = os.path.join(os.path.abspath(os.getcwd()), "data", "processed", "streaming")
STREAMING_DIR = os.path.join(os.path.abspath(os.getcwd()), "data", "raw", "streaming")


class StreamProcessor:
    def __init__(self, watermark_manager=None):
        self.wm = watermark_manager or WatermarkManager()
        os.makedirs(PROCESSED_DIR, exist_ok=True)
        os.makedirs(STREAMING_DIR, exist_ok=True)

    def discover_new_files(self):
        """Find new streaming batch files not yet processed."""
        pattern = os.path.join(STREAMING_DIR, "batch_*_orders.csv")
        all_files = glob.glob(pattern)

        new_batches = []
        for fpath in sorted(all_files):
            base_name = os.path.basename(fpath)
            source_key = f"streaming:{base_name}"
            mod_time = os.path.getmtime(fpath)
            mod_time_iso = datetime.fromtimestamp(mod_time).isoformat()
            row_count = self._count_csv_rows(fpath)

            if self.wm.is_new_data(source_key, mod_time_iso, row_count):
                batch_id = base_name.split("_")[1]
                new_batches.append({
                    "batch_id": batch_id,
                    "file_path": fpath,
                    "source_key": source_key,
                    "mod_time": mod_time_iso,
                    "row_count": row_count,
                })

        return new_batches

    def _count_csv_rows(self, fpath):
        try:
            with open(fpath, "r") as f:
                return max(0, sum(1 for _ in f) - 1)
        except Exception:
            return 0

    def process_batch_files(self, new_batches):
        """Process each new batch: read CSV -> clean -> write Parquet."""
        for batch in new_batches:
            logger.info(f"Processing streaming batch {batch['batch_id']}: {batch['file_path']}")

            try:
                df = pd.read_csv(batch["file_path"], encoding="utf-8")
            except UnicodeDecodeError:
                df = pd.read_csv(batch["file_path"], encoding="latin-1")

            df.columns = [c.lower().replace(" ", "_").replace("-", "_") for c in df.columns]

            if "order_date" in df.columns:
                df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
            if "ship_date" in df.columns:
                df["ship_date"] = pd.to_datetime(df["ship_date"], errors="coerce")

            if "quantity" in df.columns:
                df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype(int)
            if "sales" in df.columns:
                df["sales"] = pd.to_numeric(df["sales"], errors="coerce").fillna(0.0)
            if "profit" in df.columns:
                df["profit"] = pd.to_numeric(df["profit"], errors="coerce").fillna(0.0)
            if "discount" in df.columns:
                df["discount"] = pd.to_numeric(df["discount"], errors="coerce").fillna(0.0)

            df = df.drop_duplicates()

            batch_output_dir = os.path.join(PROCESSED_DIR, f"batch_{batch['batch_id']}")
            if os.path.exists(batch_output_dir):
                shutil.rmtree(batch_output_dir, ignore_errors=True)
            os.makedirs(batch_output_dir, exist_ok=True)

            df.to_parquet(os.path.join(batch_output_dir, "orders.parquet"), index=False)

            self.wm.set_watermark(
                batch["source_key"],
                batch["mod_time"],
                batch["row_count"],
                batch["file_path"]
            )
            logger.info(f"Batch {batch['batch_id']} processed ({len(df)} rows) and watermarked")

    def process_all(self):
        new_batches = self.discover_new_files()
        if not new_batches:
            logger.info("No new streaming data to process")
            return 0
        self.process_batch_files(new_batches)
        return len(new_batches)

    def stop(self):
        pass
