"""
Simulasi TallRunner tanpa HP: game tiruan (peta, badge, panel, koin) dengan jam virtual.

  .venv\\Scripts\\python.exe tests/sim_tall.py

Yang diuji: navigasi scroll, baca panel, unlock, urutan tall (termurah -> termahal), tunggu koin,
MAX, dan profil yang dipakai ulang. Ekonominya karangan, jadi waktunya BUKAN perkiraan waktu di game.
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv2
import config
import mouse_controller
import ocr
import panel_reader as pr
import profile_recorder
import tall_runner

BLUE, SHADE, GRAY, RED = (254, 190, 75), (204, 152, 60), (204, 204, 204), (82, 88, 255)
MAX_LEVEL = 40


class Clock:
    t = 1000.0

    def monotonic(self):
        return self.t

    def sleep(self, s):
        self.t += s
        GAME.tick(s)

    def strftime(self, _):
        return "sim"


class Game:
    def __init__(self, foods, points, height):
        rng = np.random.default_rng(1)
        small = rng.integers(60, 190, (height // 12 + 1, 29, 3), np.uint8)
        self.map = cv2.resize(small, (348, (height // 12 + 1) * 12), interpolation=cv2.INTER_NEAREST)[:height, :342]
        self.h, self.off = height, height - 733
        self.st = [dict(food=f, x=x, y=y, lvl=0, base=20 * 6 ** i, tile=f is None)
                   for i, (f, (x, y)) in enumerate(zip(foods, points))]
        self.coins, self.open, self.down, self.log = 200.0, None, False, []
        self.scrolls = 0
        self.taps = Counter()

    def price(self, s):
        return s["base"] * (3 if s["lvl"] == 0 else 1.12 ** s["lvl"])

    def buy(self, s):
        if s["lvl"] < (1 if s["tile"] else MAX_LEVEL) and self.coins >= self.price(s):
            self.coins -= self.price(s)
            s["lvl"] += 1
            self.log.append((s["food"], s["lvl"]))
            return True

    def tick(self, dt):
        self.coins += dt * sum(s["base"] * s["lvl"] * 0.6 for s in self.st if not s["tile"])
        if self.down and self.open and self.open["lvl"] > 0:
            for _ in range(max(1, int(dt / 0.05))):
                self.buy(self.open)

    def frame(self):
        img = self.map[self.off:self.off + 733].copy()
        for s in self.st:
            y = s["y"] - self.off
            if not 80 < y < 640 or (s["tile"] and s["lvl"]):
                continue
            cv2.circle(img, (s["x"], y), 9, (40, 120, 60), -1)
            if s["lvl"] < MAX_LEVEL and self.coins >= self.price(s):
                cv2.circle(img, (s["x"] - 10, y - 10), 8, RED, -1)
                cv2.rectangle(img, (s["x"] - 14, y - 12), (s["x"] - 6, y - 10), (255, 255, 255), -1)   # panah
                cv2.rectangle(img, (s["x"] - 12, y - 14), (s["x"] - 8, y - 6), (255, 255, 255), -1)
        s = self.open
        if s:
            x, y = pr.button_for(s["x"], s["y"] - self.off)
            top = 48 if s["lvl"] == 0 else 122
            cv2.rectangle(img, (x - 67, y - top), (x + 66, y + 32), (255, 255, 255), -1)
            tip = np.array([(s["x"] - 10, y + 30), (s["x"] + 10, y + 30), (s["x"], y + 42)])
            cv2.fillPoly(img, [tip], (255, 255, 255))
            full = s["lvl"] >= MAX_LEVEL
            col = BLUE if not full and self.coins >= self.price(s) else GRAY
            cv2.rectangle(img, (x - 59, y - 22), (x + 59, y + 21), col, -1)
            if full:
                cv2.putText(img, "MAX", (x - 20, y + 6), 0, 0.5, (255, 255, 255), 2)
            else:
                cv2.circle(img, (x - 28, y), 7, (60, 150, 233), -1)
                cv2.putText(img, "1.2B", (x - 18, y + 6), 0, 0.5, (255, 255, 255) if col == BLUE else (0, 0, 255), 2)
        img[650:] = 90
        return np.ascontiguousarray(img)


TAP_CLOSES = False
EAT_AFTER_BUY = False


class Mouse(mouse_controller.MouseController):
    def __init__(self):
        self.hwnd = 0

    def click(self, x, y, relative=True):
        if self.is_in_forbidden_zone(x, y):
            return
        CLOCK.sleep(0.14)
        GAME.taps["tap"] += 1
        s = GAME.open
        if s:
            bx, by = pr.button_for(s["x"], s["y"] - GAME.off)
            if abs(x - bx) < 60 and abs(y - by) < 22:
                if s["lvl"] == 0 and GAME.buy(s):
                    GAME.open = None
                    GAME.eat = EAT_AFTER_BUY
                return
            if abs(x - bx) < 76 and by - (48 if s["lvl"] == 0 else 122) < y < by + 32:
                GAME.taps["tertutup"] += 1
                return                      # panel menelan ketukan ke station di belakangnya
            if TAP_CLOSES:
                GAME.open = None            # seperti game asli: ketukan pertama hanya menutup panel lama
                return
        if getattr(GAME, "eat", False):
            GAME.eat = False                # seperti game asli: ketukan pertama setelah unlock terbuang
            return
        hit = [s for s in GAME.st if abs(s["x"] - x) < 16 and abs(s["y"] - GAME.off - y) < 16
               and not (s["tile"] and s["lvl"])]
        GAME.open = hit[0] if hit else None

    def press(self, x, y):
        bx, by = pr.button_for(GAME.open["x"], GAME.open["y"] - GAME.off)
        assert abs(x - bx) < 55 and abs(y - by) < 20, "menahan di luar tombol"
        GAME.down = True

    def release(self):
        GAME.down = False

    def drag(self, x0, y0, x1, y1, duration=0.3, relative=True, hold_end=0.0):
        CLOCK.sleep(duration + hold_end + 0.12)
        GAME.scrolls += 1
        d = y0 - y1
        s = GAME.open
        if s:
            bx, by = pr.button_for(s["x"], s["y"] - GAME.off)
            if abs(x0 - bx) < 67 and by - (48 if s["lvl"] == 0 else 122) < y0 < by + 32:
                GAME.taps["drag tertelan"] += 1
                return                          # drag yang dimulai di atas panel tidak menggeser peta
        GAME.off = max(0, min(GAME.h - 733, GAME.off + int(np.sign(d) * max(0, abs(d) - 9))))


def make_bot():
    return SimpleNamespace(
        mouse_controller=Mouse(), running=True, stats_clicks=20, templates={}, image_matcher=None,
        window_capture=SimpleNamespace(hwnd=0, capture=capture),
        state_machine=SimpleNamespace(time_in_state=defaultdict(float), visits=Counter()))


def capture():
    CLOCK.sleep(0.03)
    return GAME.frame()


def fake_ocr(_img, scale=3):
    return [{"text": f"Level {GAME.open['lvl']}"}, {"text": GAME.open["food"]}]


def run(profile, limit=1500):
    rec = SimpleNamespace(profile=profile, pano=GAME.map.copy())
    fallback = SimpleNamespace(step=lambda: (CLOCK.sleep(1), GAME.taps.update(fallback=1))[0])
    r = tall_runner.TallRunner(make_bot(), rec, fallback)
    r._first = False
    r._next_box = float("inf")
    t0 = CLOCK.t
    while CLOCK.t - t0 < limit:
        CLOCK.sleep(config.CYCLE_DELAY)
        if r.step() == tall_runner.ALL_MAXED:
            return r, CLOCK.t - t0
    raise AssertionError(f"tidak selesai: {[(s['food'], s['lvl']) for s in GAME.st]} {profile['stations']}")


FOODS = ["Doner Kebab", "Burger", "Soda", "Wrap", "Turkish Coffee"]
# Wrap tertutup panel Doner Kebab yang terbuka.
# Doner Kebab & Burger bersebelahan: panel keduanya muncul di posisi layar yang sama
LAYOUT = [(41, 953), (77, 953), (300, 1300), (41, 840), (296, 1650)]


def new_game():
    global GAME
    GAME = Game(FOODS + [None], LAYOUT + [(150, 1500)], 2000)


CLOCK = Clock()
new_game()
tall_runner.time = CLOCK
tall_runner.save_profile = lambda p: None
profile_recorder.save_profile = lambda p: None
ocr.read_lines = fake_ocr

def check_result(prof, ordered=True):
    first_max = [next(i for i, e in enumerate(GAME.log) if e == (f, MAX_LEVEL)) for f in FOODS]
    assert not ordered or first_max == sorted(first_max), f"urutan MAX salah: {first_max}"
    named = {s.get("food"): (s["x"], s["y"]) for s in prof["stations"] if s.get("food")}
    assert set(named) == set(FOODS), named
    for f, (x, y) in zip(FOODS, LAYOUT):
        assert abs(named[f][0] - x) <= 5 and abs(named[f][1] - y) <= 5, (f, named[f], (x, y))
    assert GAME.st[-1]["lvl"] == 1, "petak unlock tidak dibeli"


def profiled():
    """Profil yang sudah lengkap, seperti setelah kunjungan pertama."""
    return {"foods": FOODS, "stations": [
        {"id": i + 1, "x": x, "y": y, "food": f, "type": "food", "upgrades": 1, "hold_seconds": 0.0,
         "last_seen": "", "button": None} for i, (f, (x, y)) in enumerate(zip(FOODS, LAYOUT))]}


def scenario_baru():
    prof = {"foods": FOODS, "stations": []}
    _, secs = run(prof)
    check_result(prof, ordered=False)       # makanan yang belum ditemukan tidak bisa diurutkan di kunjungan pertama
    return f"restoran baru: {secs:.0f}s virtual, scroll {GAME.scrolls}, ketuk {GAME.taps['tap']}"


def scenario_profil():
    prof = profiled()
    _, secs = run(prof)
    check_result(prof)
    return f"profil sudah ada: {secs:.0f}s virtual, scroll {GAME.scrolls}, ketuk {GAME.taps['tap']}"


def scenario_macet():
    """Harga naik tajam: makanan berikutnya harus sempat dikerjakan sebelum yang pertama MAX."""
    config.TALL_MAX_WAIT = 3
    Game.price = lambda self, s: s["base"] * (3 if s["lvl"] == 0 else 1.22 ** s["lvl"])
    _, secs = run(profiled(), limit=6000)
    assert GAME.log.index(("Burger", 2)) < GAME.log.index(("Doner Kebab", MAX_LEVEL)), "tidak pindah saat koin macet"
    return f"koin macet: tetap selesai, {secs:.0f}s virtual"


def scenario_hantu():
    """Station di profil yang tidak ada di game tidak boleh membuat bot berhenti."""
    prof = profiled()
    prof["stations"].append({"id": 99, "x": 100, "y": 1100, "food": None, "type": "food", "upgrades": 1,
                             "hold_seconds": 0.0, "last_seen": "", "button": None})
    run(prof)
    return "station hantu: dilewati"


def scenario_tertutup():
    """Panel Doner Kebab terbuka dan menutupi Wrap: Wrap tetap harus bisa dibuka."""
    prof = profiled()
    GAME.off = 953 - 480
    for s in GAME.st:
        s["lvl"] = 1
    rec = SimpleNamespace(profile=prof, pano=GAME.map.copy())
    r = tall_runner.TallRunner(make_bot(), rec, None)
    r.offset = GAME.off
    doner, wrap = prof["stations"][0], prof["stations"][3]
    assert r._open(doner), "panel Doner Kebab tidak terbuka"
    assert r._open(wrap) and GAME.open["food"] == "Wrap", f"Wrap tertutup panel ({dict(GAME.taps)})"
    return "station tertutup panel: tetap terbuka"


SCENARIOS = {"tertutup": scenario_tertutup, "baru": scenario_baru, "profil": scenario_profil, "macet": scenario_macet, "hantu": scenario_hantu}

if __name__ == "__main__":
    import logging
    import subprocess
    args = [a for a in sys.argv[1:] if a != "-v"]
    if args:                                    # satu skenario di proses ini
        if "-v" in sys.argv:
            logging.basicConfig(level=logging.INFO, format="%(message)s")
        print("OK", SCENARIOS[args[0]]())
    else:                                       # semua skenario, masing-masing di prosesnya sendiri
        procs = [subprocess.Popen([sys.executable, __file__, n]) for n in SCENARIOS]
        sys.exit(max(p.wait() for p in procs))
