"""
Tuning parameter bot per jenis stage (langkah 5).

Parameter yang diatur (atribut EatventureBot):
  max_scroll_count      drag per arah sebelum berbalik arah
  cycles_before_scroll  siklus scan sebelum scroll paksa
  upgrades_before_stats upgrade station sebelum membuka panel stats
  stats_clicks          jumlah klik di panel stats
  max_hold_time         detik maksimal menahan tombol upgrade station
  boxes_every           cari box tiap N siklus

BASE = perilaku bot sebelum tuning. TUNED = hipotesis yang sedang diuji; hasilnya dibandingkan
lewat logs/stage_times.csv dan logs/stage_states.csv (tuning_report.py).

config.TUNING_MODE:
  "tuned" -> semua stage memakai TUNED
  "base"  -> semua stage memakai BASE
  "ab"    -> bergantian per stage (perbandingan paling adil, karena kondisinya mirip)
"""
import logging
import math

import config
import mapping

logger = logging.getLogger(__name__)

VERSION = "t1"   # naikkan jika nilai TUNED diubah, supaya data lama dan baru tidak tercampur

BASE = {
    "max_scroll_count": 5,
    "cycles_before_scroll": 2,
    "upgrades_before_stats": 2,
    "stats_clicks": config.STATS_UPGRADE_CLICK_COUNT,
    "max_hold_time": 10.0,
    "boxes_every": 1,
}

# Hipotesis t1, dari pengukuran 16 Des 2026 (9 menit live test): SCROLL 25% waktu, OPEN_BOXES 22%,
# FIND_RED_ICONS 20%, HOLD (upgrade) hanya 13%. Stand/truk (jenis 1-3) cuma ~1.3 layar tinggi.
TUNED_BY_KIND = {
    1: {"cycles_before_scroll": 3, "boxes_every": 2},   # stand kecil, 1 station
    2: {"cycles_before_scroll": 3, "boxes_every": 2},   # stand besar
    3: {"cycles_before_scroll": 3, "boxes_every": 2},   # truk
    4: {"boxes_every": 2},                              # restoran kecil
    5: {"boxes_every": 2},                              # restoran besar
}
TUNED_BY_RESTAURANT = {}       # override per restoran, contoh: {"Mezze Bar": {"max_hold_time": 12}}

FALLBACK_SCROLL_BY_KIND = {1: 2, 2: 2, 3: 3, 4: 4, 5: 5}
SCREEN_H = 733
FLING_PX = 250   # perkiraan geser satu drag bot (dengan momentum)


def scroll_steps(map_height, kind):
    """Drag per arah supaya seluruh peta tersapu: dari tinggi panorama profil jika ada."""
    if not map_height:
        return FALLBACK_SCROLL_BY_KIND.get(kind, BASE["max_scroll_count"])
    extra = max(0, map_height - SCREEN_H)
    return max(1, min(8, math.ceil(extra / FLING_PX) + 1))


def _mode_variant(stage_counter):
    mode = getattr(config, "TUNING_MODE", "tuned")
    if mode == "ab":
        return "tuned" if stage_counter % 2 == 0 else "base"
    return "base" if mode == "base" else "tuned"


def params_for(restaurant, map_height=None, stage_counter=0):
    """(params, label). label dicatat di kolom runner CSV, mis. 'base' atau 't1'."""
    variant = _mode_variant(stage_counter)
    params = dict(BASE)
    if variant == "base":
        return params, "base"
    kind = mapping.restaurant_info(restaurant)[0]
    params["max_scroll_count"] = scroll_steps(map_height, kind)
    params.update(TUNED_BY_KIND.get(kind, {}))
    params.update(TUNED_BY_RESTAURANT.get(restaurant, {}))
    return params, VERSION


def apply(bot, params):
    for k, v in params.items():
        setattr(bot, k, v)
    # mulai stage dari keadaan scroll yang bersih
    bot.scroll_count = 0
    bot.scroll_direction = "down"
    bot.cycle_counter = 0


def describe(params):
    keys = ["max_scroll_count", "cycles_before_scroll", "boxes_every", "upgrades_before_stats",
            "stats_clicks", "max_hold_time"]
    short = {"max_scroll_count": "scroll", "cycles_before_scroll": "siklus/scroll",
             "boxes_every": "box tiap", "upgrades_before_stats": "upgrade/stats",
             "stats_clicks": "klik stats", "max_hold_time": "hold max"}
    return ", ".join(f"{short[k]} {params[k]}" for k in keys)
