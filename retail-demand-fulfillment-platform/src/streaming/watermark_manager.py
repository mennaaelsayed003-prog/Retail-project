import json
import os
from datetime import datetime
from src.utils.logger import setup_logger

logger = setup_logger("watermark_manager")

WATERMARK_FILE = os.path.join(os.path.abspath(os.getcwd()), "data", "watermark.json")


class WatermarkManager:
    def __init__(self, watermark_file=WATERMARK_FILE):
        self.watermark_file = watermark_file
        self.watermarks = self._load()

    def _load(self):
        if os.path.exists(self.watermark_file):
            try:
                with open(self.watermark_file, "r") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load watermark file: {e}")
        return {}

    def save(self):
        os.makedirs(os.path.dirname(self.watermark_file), exist_ok=True)
        with open(self.watermark_file, "w") as f:
            json.dump(self.watermarks, f, indent=2, default=str)

    def get_watermark(self, source_key):
        return self.watermarks.get(source_key, {})

    def set_watermark(self, source_key, last_modified, row_count=None, file_path=None):
        self.watermarks[source_key] = {
            "last_processed": datetime.now().isoformat(),
            "last_file_modification": last_modified,
            "row_count": row_count,
            "file_path": file_path,
        }
        self.save()

    def is_new_data(self, source_key, current_mod_time, current_row_count=None):
        wm = self.get_watermark(source_key)
        if not wm:
            return True

        last_mod = wm.get("last_file_modification")
        if last_mod and current_mod_time:
            try:
                from datetime import datetime
                if isinstance(last_mod, str):
                    last_mod_dt = datetime.fromisoformat(last_mod)
                else:
                    last_mod_dt = datetime.fromisoformat(str(last_mod))

                if isinstance(current_mod_time, str):
                    current_mod_dt = datetime.fromisoformat(current_mod_time)
                else:
                    current_mod_dt = datetime.fromisoformat(str(current_mod_time))

                if current_mod_dt <= last_mod_dt:
                    return False
            except (ValueError, TypeError):
                pass

        if current_row_count is not None and wm.get("row_count") is not None:
            if current_row_count <= wm["row_count"]:
                return False

        return True

    def reset(self):
        self.watermarks = {}
        if os.path.exists(self.watermark_file):
            os.remove(self.watermark_file)
        logger.info("Watermark reset: all sources will be fully re-processed")
