"""
Recorder profil restoran (langkah 3): belajar sekali, dipakai berkali-kali.

Selama GenericStageRunner bekerja, recorder:
  1. sekali per restoran memindai peta dari atas ke bawah dengan scroll terkendali dan menyimpan
     panorama di profiles/maps/<restoran>.png (sekitar 20 detik);
  2. setiap kali bot berhasil meng-upgrade station, mencari posisi layar di panorama
     (scroll_tracker.locate) lalu menyimpan posisi station di peta ke profiles/<restoran>.json.

Station yang posisinya berdekatan (<= MERGE_PX) dianggap station yang sama.
Nama makanan belum dibaca (perlu OCR, langkah 4).
Recorder tidak pernah boleh menghentikan bot: semua error ditangkap dan dicatat di log.
"""
import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path

import cv2

import config
import mapping
import scroll_tracker as st

logger = logging.getLogger(__name__)

PROFILES_DIR = Path("profiles")
MAPS_DIR = PROFILES_DIR / "maps"
MERGE_PX = 22
STALE_AFTER_MISSES = 4   # gagal locate berturut-turut -> peta dianggap usang, pindai ulang
SCAN_MAX_STEPS = 30
SCAN_HOLD = 0.25         # jari diam sebelum dilepas -> scroll tanpa momentum


def slug(restaurant):
    return restaurant.lower().replace("'", "").replace(" ", "_")


def profile_path(restaurant):
    return PROFILES_DIR / f"{slug(restaurant)}.json"


def map_path(restaurant):
    return MAPS_DIR / f"{slug(restaurant)}.png"


def _now():
    return datetime.now().isoformat(timespec="seconds")


def load_profile(restaurant):
    p = profile_path(restaurant)
    if p.exists():
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    kind, max_level, foods = mapping.restaurant_info(restaurant)
    return {
        "restaurant": restaurant,
        "kind": kind,
        "max_level": max_level,
        "foods": foods,
        "map": None,
        "stations": [],
        "visits": [],
        "unlocated": 0,
        "updated_at": None,
    }


def save_profile(profile):
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    profile["updated_at"] = _now()
    path = profile_path(profile["restaurant"])
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def merge_station(stations, x, y, hold_s, button):
    """Gabungkan pengamatan ke station terdekat, atau buat station baru. Return station."""
    best, best_d = None, None
    for s in stations:
        d = ((s["x"] - x) ** 2 + (s["y"] - y) ** 2) ** 0.5
        if d <= MERGE_PX and (best_d is None or d < best_d):
            best, best_d = s, d
    now = _now()
    if best is None:
        best = {"id": len(stations) + 1, "x": int(x), "y": int(y), "upgrades": 0,
                "hold_seconds": 0.0, "first_seen": now, "last_seen": now, "button": None}
        stations.append(best)
    else:
        n = best["upgrades"]
        # rata-rata berjalan supaya posisi makin akurat
        best["x"] = int(round((best["x"] * n + x) / (n + 1)))
        best["y"] = int(round((best["y"] * n + y) / (n + 1)))
    best["upgrades"] += 1
    best["hold_seconds"] = round(best["hold_seconds"] + hold_s, 1)
    best["last_seen"] = now
    if button is not None:
        best["button"] = [int(button[0]), int(button[1])]  # posisi tombol upgrade di layar
    return best


class ProfileRecorder:
    def __init__(self, bot, restaurant, city_no=None, city_name=None):
        self.bot = bot
        self.restaurant = restaurant
        self.profile = load_profile(restaurant)
        self.pano = None
        mp = map_path(restaurant)
        if self.profile.get("map") and mp.exists():
            self.pano = cv2.imread(str(mp))
        self.last_offset = None
        self._nominal = 184             # px per drag terkendali (diperbarui dari hasil ukur)
        self.misses = 0
        self.recorded = 0
        if city_no is not None:
            self.profile["visits"].append({"city_no": city_no, "city": city_name, "started": _now()})
            save_profile(self.profile)

    @property
    def needs_scan(self):
        return self.pano is None

    def summary(self):
        st_ = self.profile["stations"]
        return (f"{len(st_)} station, {sum(s['upgrades'] for s in st_)} upgrade terekam, "
                f"peta {'ada' if self.pano is not None else 'belum ada'}")

    # ---------- pemindaian peta ----------
    def _settle(self):
        wc = self.bot.window_capture
        prev = wc.capture()
        for _ in range(10):
            time.sleep(0.2)
            cur = wc.capture()
            dy, _ = st.measure_shift(prev, cur)
            if dy is not None and abs(dy) <= 1:
                return cur
            prev = cur
        return prev

    def _dialog_visible(self, img):
        """Nama dialog (Open/unlock) yang menutupi peta, atau None."""
        bot = self.bot
        checks = [("newLevel", img[:config.MAX_SEARCH_Y, :], config.FLY_OPEN_THRESHOLD),
                  ("unlock", img, config.UNLOCK_THRESHOLD)]
        for name, area, thr in checks:
            if name in getattr(bot, "templates", {}):
                t, m = bot.templates[name]
                found, _, _, _ = bot.image_matcher.find_template(area, t, mask=m, threshold=thr,
                                                                 template_name=name)
                if found:
                    return name
        return None

    def _drag(self, direction):
        s, e = config.SCROLL_START_POS, config.SCROLL_END_POS
        a, b = (e, s) if direction == "up" else (s, e)
        self.bot.mouse_controller.drag(a[0], a[1], b[0], b[1], duration=0.3, hold_end=SCAN_HOLD)

    def _step(self, direction, before):
        """Satu drag terkendali. Return (dy, after). Ukur ulang sekali jika belum yakin."""
        self._drag(direction)
        after = self._settle()
        dy, _ = st.measure_shift(before, after, direction)
        if dy is None:
            time.sleep(0.4)
            after = self._settle()
            dy, _ = st.measure_shift(before, after, direction)
        if dy is None:
            # lantai kosong / pola berulang: drag terkendali selalu menggeser jarak yang sama
            dy = st.shift_by_overlap(before, after, self._nominal * (1 if direction == "up" else -1))
            logger.info(f"[Recorder] Area polos, geseran diukur dari drag terkendali: {dy}")
            if dy is None:
                Path(config.LOGS_DIR, "scan").mkdir(parents=True, exist_ok=True)
                for tag, im in (("before", before), ("after", after)):
                    cv2.imwrite(str(Path(config.LOGS_DIR, "scan", f"{slug(self.restaurant)}_{tag}.png")), im)
        elif abs(dy) > 150:
            self._nominal = abs(dy)
        return dy, after

    def _step_or_end(self, direction, before):
        """Seperti _step, tapi "tidak bergerak" (= ujung peta) harus terbukti dua kali: satu drag yang
        tidak tertangkap game pernah membuat peta terpotong."""
        dy, after = self._step(direction, before)
        if dy is not None and abs(dy) <= st.STILL_PX:
            dy, after = self._step(direction, after)
        return dy, after

    def scan_map(self):
        """Pindai peta dari puncak ke dasar. Return True jika panorama tersimpan."""
        bot = self.bot
        t0 = time.monotonic()
        bot.mouse_controller.click(*config.IDLE_CLICK_POS)
        time.sleep(0.3)
        cur = self._settle()
        dialog = self._dialog_visible(cur)
        if dialog:
            logger.info(f"[Recorder] Dialog '{dialog}' masih terbuka, pemindaian peta ditunda")
            return False
        logger.info(f"[Recorder] Memindai peta {self.restaurant} (scroll terkendali)...")

        for _ in range(SCAN_MAX_STEPS):          # ke puncak
            if not bot.running:
                return False
            dy, cur = self._step_or_end("up", cur)
            if dy is not None and abs(dy) <= st.STILL_PX:
                break
        else:
            logger.warning("[Recorder] Puncak peta tidak tercapai, pemindaian dibatalkan")
            return False

        frames = [(0, cur)]
        for _ in range(SCAN_MAX_STEPS):          # turun sampai dasar
            if not bot.running:
                return False
            dy, cur = self._step_or_end("down", frames[-1][1])
            if dy is None:
                logger.warning(f"[Recorder] Scroll tidak terukur di offset {frames[-1][0]}, "
                               f"pemindaian dibatalkan (dicoba lagi nanti)")
                return False
            if abs(dy) <= st.STILL_PX:
                break
            frames.append((frames[-1][0] - dy, cur))

        self.pano = st.build_panorama(frames)
        MAPS_DIR.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(map_path(self.restaurant)), self.pano)
        self.profile["map"] = {"file": map_path(self.restaurant).name, "height": int(self.pano.shape[0]),
                               "frames": len(frames), "scanned_at": _now()}
        save_profile(self.profile)
        self.last_offset = frames[-1][0]
        self.misses = 0
        logger.info(f"[Recorder] Peta {self.restaurant} tersimpan: tinggi {self.pano.shape[0]}px, "
                    f"{len(frames)} frame, {time.monotonic() - t0:.1f}s")
        return True

    # ---------- perekaman station ----------
    def on_station_upgraded(self, click_xy, frame, hold_seconds=0.0, button_xy=None):
        """Dipanggil bot setelah hold upgrade station selesai. frame = screenshot saat red icon
        ditemukan (sebelum panel terbuka)."""
        if self.pano is None or frame is None:
            return None
        off, sup = st.locate(frame, self.pano, near=self.last_offset)
        if off is None and self.last_offset is not None:
            off, sup = st.locate(frame, self.pano)           # cari ke seluruh peta
        if off is None:
            self.misses += 1
            self.profile["unlocated"] = self.profile.get("unlocated", 0) + 1
            logger.info(f"[Recorder] Posisi layar tidak ditemukan di peta (dukungan {sup}), "
                        f"station tidak direkam")
            if self.misses >= STALE_AFTER_MISSES:
                logger.info("[Recorder] Peta tampaknya usang (station baru terbuka?), pindai ulang nanti")
                self.pano = None
            save_profile(self.profile)
            return None
        self.misses = 0
        self.last_offset = off
        x, y = click_xy
        s = merge_station(self.profile["stations"], x, y + off, hold_seconds, button_xy)
        self.recorded += 1
        save_profile(self.profile)
        logger.info(f"[Recorder] Station #{s['id']} di peta ({s['x']}, {s['y']}) "
                    f"[layar ({int(x)}, {int(y)}), offset {off}], upgrade ke-{s['upgrades']}")
        return s
