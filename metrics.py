"""Catat waktu per stage ke logs/stage_times.csv (satu baris per stage selesai)."""
import csv
from datetime import datetime
from pathlib import Path

import config

FIELDS = ["finished_at", "city_no", "city", "stage", "restaurant", "runner",
          "active_seconds", "active_minutes"]


def stage_times_path():
    return Path(config.LOGS_DIR) / "stage_times.csv"


def log_stage(progress, runner_name, active_seconds):
    path = stage_times_path()
    path.parent.mkdir(exist_ok=True)
    new_file = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        w.writerow({
            "finished_at": datetime.now().isoformat(timespec="seconds"),
            "city_no": progress.city_no,
            "city": progress.city_name,
            "stage": progress.stage_idx + 1,
            "restaurant": progress.restaurant,
            "runner": runner_name,
            "active_seconds": round(active_seconds, 1),
            "active_minutes": round(active_seconds / 60, 2),
        })
    return path
