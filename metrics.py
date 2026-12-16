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


# ---- rincian waktu per state (langkah 5: tuning) ----
STATES = ["FIND_RED_ICONS", "CLICK_RED_ICON", "CHECK_UNLOCK", "SEARCH_UPGRADE_STATION",
          "HOLD_UPGRADE_STATION", "OPEN_BOXES", "UPGRADE_STATS", "SCROLL", "CHECK_NEW_LEVEL",
          "TRANSITION_LEVEL", "WAIT_FOR_UNLOCK"]
STATE_FIELDS = (["finished_at", "city_no", "city", "stage", "restaurant", "kind", "runner",
                 "active_seconds", "bot_seconds", "holds", "scrolls"]
                + [f"s_{s}" for s in STATES])


def stage_states_path():
    return Path(config.LOGS_DIR) / "stage_states.csv"


def log_states(progress, runner_name, active_seconds, time_in_state, visits):
    """Satu baris per stage: berapa detik bot di tiap state (sisanya: Supervisor, Renovate/Fly,
    pemindaian peta, OCR)."""
    import mapping
    path = stage_states_path()
    path.parent.mkdir(exist_ok=True)
    new_file = not path.exists()
    row = {
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "city_no": progress.city_no,
        "city": progress.city_name,
        "stage": progress.stage_idx + 1,
        "restaurant": progress.restaurant,
        "kind": mapping.restaurant_info(progress.restaurant)[0],
        "runner": runner_name,
        "active_seconds": round(active_seconds, 1),
        "bot_seconds": round(sum(time_in_state.values()), 1),
        "holds": visits.get("HOLD_UPGRADE_STATION", 0),
        "scrolls": visits.get("SCROLL", 0),
    }
    for s in STATES:
        row[f"s_{s}"] = round(time_in_state.get(s, 0.0), 1)
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=STATE_FIELDS)
        if new_file:
            w.writeheader()
        w.writerow(row)
    return path
