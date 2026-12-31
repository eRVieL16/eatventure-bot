"""
Locator (langkah 4): baca posisi city/stage dari layar game dengan OCR, lalu cocokkan ke mapping.

Sumber teks:
- menu Renovate (tombol palu, stage biasa): "Before: <restoran sekarang>", "After: <restoran berikutnya>"
- menu Fly (tombol pesawat, stage terakhir): "Fly to <city berikutnya>"
- dialog kedatangan: "<restoran baru>" + tombol Open

Satu pasangan (sekarang -> berikutnya) biasanya muncul di beberapa city (city "kembar"), jadi
pilihan akhir memakai progress.json sebagai petunjuk: city di progress diutamakan, lalu city
kandidat terdekat ke depan. Hasil dianggap YAKIN jika city progress termasuk kandidat atau
kandidatnya hanya satu city.

CLI (bot tidak perlu jalan, jendela scrcpy harus terbuka):
  .venv\\Scripts\\python.exe locator.py          -> baca layar, tampilkan hasil
  .venv\\Scripts\\python.exe locator.py --fix    -> sama, lalu perbaiki progress.json jika YAKIN
"""
import difflib
import logging
import sys
import time
from dataclasses import dataclass, field

import config
import mapping
import ocr

logger = logging.getLogger(__name__)

MENU_BOX = (45, 195, 300, 560)  # x0, y0, x1, y1: panel menu Renovate/Fly (koordinat client)
NAME_CUTOFF = 0.8


def _best(text, names, cutoff=NAME_CUTOFF):
    """Nama terdekat (tanpa peduli huruf besar/kecil) atau None."""
    t = text.strip().lower()
    best, score = None, 0.0
    for n in names:
        s = difflib.SequenceMatcher(None, t, n.lower()).ratio()
        if s > score:
            best, score = n, s
    return best if score >= cutoff else None


def _restaurant(text):
    return _best(text, mapping.RESTAURANTS)


def _city(text):
    return _best(text, [c for c, _ in mapping.CITY_ORDER])


# ---------------- parsing teks OCR ----------------
@dataclass
class Reading:
    source: str                     # "renovate", "fly", "arrival", atau "none"
    current: str = None             # restoran sekarang (renovate)
    next_restaurant: str = None     # restoran berikutnya (renovate) / restoran baru (arrival)
    next_city: str = None           # fly
    texts: list = field(default_factory=list)

    def __str__(self):
        if self.source == "renovate":
            return f"Renovate: {self.current} -> {self.next_restaurant}"
        if self.source == "fly":
            return f"Fly to {self.next_city}"
        if self.source == "arrival":
            return f"Dialog Open: {self.next_restaurant}"
        return "tidak terbaca"


def _complete_pair(lines, mid, left, right):
    """Nama dua baris kadang terbaca sebagian ("Fast" dari "Fast Food"). Lengkapi dari pasangan
    (sekarang -> berikutnya) yang memang ada di mapping, hanya jika pilihannya tepat satu."""
    words = {True: [], False: []}
    for ln in lines:
        t = ln["text"].strip().lower()
        if len(t) >= 3 and t not in ("before", "after", "rewards", "renovate"):
            words[ln["x"] + ln["w"] / 2 < mid].append(t)

    def fits(name, known, side):
        if known:
            return name == known
        return any(w in name.lower().split() or name.lower().startswith(w) for w in words[side])

    pairs = {(a, b) for _, st in mapping.CITY_ORDER for a, b in zip(st, st[1:])
             if fits(a, left, True) and fits(b, right, False)}
    return pairs.pop() if (left or right) and len(pairs) == 1 else (left, right)


def parse_menu(lines):
    """lines: hasil ocr.read_lines untuk crop/menu. Return Reading."""
    texts = [ln["text"] for ln in lines]
    for ln in lines:
        low = ln["text"].lower()
        if low.startswith("fly to"):
            city = _city(ln["text"][6:])
            if city:
                return Reading("fly", next_city=city, texts=texts)
    if any("renovate" in t.lower() for t in texts):
        mid = (MENU_BOX[0] + MENU_BOX[2]) / 2
        left = right = None
        for ln in lines:
            name = _restaurant(ln["text"])
            if not name:
                continue
            cx = ln["x"] + ln["w"] / 2
            if cx < mid:
                left = left or name
            else:
                right = right or name
        if not (left and right):
            left, right = _complete_pair(lines, mid, left, right)
        if left and right:
            return Reading("renovate", current=left, next_restaurant=right, texts=texts)
    return Reading("none", texts=texts)


def parse_arrival(lines):
    """Dialog kedatangan: nama restoran di atas tombol Open."""
    texts = [ln["text"] for ln in lines]
    opens = [ln for ln in lines if ln["text"].strip().lower() in ("open", "unlock")]
    for ln in sorted(lines, key=lambda l: l["y"]):
        name = _restaurant(ln["text"])
        if name and (not opens or ln["y"] < opens[0]["y"]):
            return Reading("arrival", next_restaurant=name, texts=texts)
    return Reading("none", texts=texts)


# ---------------- mapping -> kandidat ----------------
def candidates(reading):
    """Kandidat (city_idx 1..60, stage_idx) yang cocok dengan bacaan layar."""
    out = []
    for ci, (city, stages) in enumerate(mapping.CITY_ORDER, start=1):
        if reading.source == "renovate":
            for si in range(len(stages) - 1):
                if stages[si] == reading.current and stages[si + 1] == reading.next_restaurant:
                    out.append((ci, si))
        elif reading.source == "fly":
            nxt = mapping.city_for(ci + 1)[0]
            if nxt == reading.next_city:
                out.append((ci, len(stages) - 1))
        elif reading.source == "arrival":
            for si, r in enumerate(stages):
                if r == reading.next_restaurant:
                    out.append((ci, si))
    return out


@dataclass
class Located:
    reading: Reading
    cands: list
    city_no: int = None      # nomor city absolut (lintas putaran, seperti progress.json)
    stage_idx: int = None
    confident: bool = False
    reason: str = ""

    def describe(self):
        if self.city_no is None:
            return f"{self.reading} -> posisi tidak bisa ditentukan ({self.reason})"
        return (f"{self.reading} -> {mapping.describe(self.city_no, self.stage_idx)} "
                f"[{'YAKIN' if self.confident else 'TEBAKAN'}: {self.reason}]")


def choose(reading, progress):
    """Pilih posisi absolut dari kandidat, memakai progress sebagai petunjuk."""
    cands = candidates(reading)
    res = Located(reading, cands)
    if not cands:
        res.reason = "tidak ada city di mapping yang cocok"
        return res
    n = mapping.CITIES_PER_LOOP
    base = (progress.city_no - 1) // n
    cur_idx = (progress.city_no - 1) % n + 1

    def absolute(ci):
        # nomor city absolut terdekat ke progress (boleh beda putaran)
        opts = [ci + n * k for k in (base - 1, base, base + 1) if ci + n * k >= 1]
        return min(opts, key=lambda c: (abs(c - progress.city_no), c < progress.city_no))

    same_city = [(ci, si) for ci, si in cands if ci == cur_idx]
    if same_city:
        ci, si = min(same_city, key=lambda c: abs(c[1] - progress.stage_idx))
        res.city_no, res.stage_idx, res.confident = progress.city_no, si, True
        res.reason = "city di progress cocok"
        return res
    cities = sorted({ci for ci, _ in cands})
    # tebakan: city kandidat terdekat ke depan dari progress
    def cost(c):
        d = absolute(c[0]) - progress.city_no
        return d if d >= 0 else 2 * -d
    ci, si = min(cands, key=cost)
    res.city_no, res.stage_idx = absolute(ci), si
    res.confident = len(cities) == 1
    names = ", ".join(mapping.city_for(c)[0] for c in cities)
    res.reason = ("satu-satunya city yang cocok" if res.confident
                  else f"{len(cities)} city cocok ({names}); dipilih yang terdekat dari progress")
    return res


# ---------------- baca layar ----------------
def read_menu_live(bot):
    """Buka menu kiri bawah, foto, tutup lagi (tanpa menekan Renovate/Fly). Return (Reading, img)."""
    import transition
    mc = bot.mouse_controller
    mc.click(*config.IDLE_CLICK_POS)
    time.sleep(0.3)
    mc.click(*config.NEW_LEVEL_BUTTON_POS)
    time.sleep(config.FLY_MENU_OPEN_DELAY)
    img = bot.window_capture.capture()
    mc.hwnd = bot.window_capture.hwnd
    if transition.read_menu(img) == transition.NO_MENU:
        _save_debug(img, "no_menu")
        mc.click(*config.IDLE_CLICK_POS)
        return Reading("none"), img
    mc.click(*config.FLY_MENU_CLOSE_POS)
    time.sleep(0.3)
    x0, y0, x1, y1 = MENU_BOX
    lines = ocr.read_lines(img[y0:y1, x0:x1])
    for ln in lines:            # kembali ke koordinat client
        ln["x"] += x0
        ln["y"] += y0
    reading = parse_menu(lines)
    if reading.source == "none":
        _save_debug(img, "unreadable")
        logger.info(f"[Locator] Teks menu: {[ln['text'] for ln in lines]}")
    return reading, img


def _save_debug(img, tag):
    import cv2
    from datetime import datetime
    from pathlib import Path
    d = Path(config.LOGS_DIR) / "locator"
    d.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(d / f"{datetime.now():%Y%m%d_%H%M%S}_{tag}.png"), img)


def read_arrival(img):
    return parse_arrival(ocr.read_lines(img[150:500, 30:312]))


def locate(bot, progress):
    reading, _ = read_menu_live(bot)
    return choose(reading, progress)


# ---------------- CLI ----------------
def main(argv):
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    from mouse_controller import MouseController
    from progress import Progress
    from window_capture import WindowCapture

    class _Bot:
        pass
    bot = _Bot()
    bot.window_capture = WindowCapture(config.WINDOW_TITLE, config.WINDOW_WIDTH, config.WINDOW_HEIGHT)
    bot.mouse_controller = MouseController(bot.window_capture.hwnd, config.CLICK_DELAY)
    bot.mouse_controller.bring_window_to_front()
    time.sleep(0.3)
    prog = Progress.load()
    print("progress.json :", prog.describe())
    res = locate(bot, prog)
    print("layar game    :", res.describe())
    if res.city_no is None:
        return 1
    same = (res.city_no, res.stage_idx) == (prog.city_no, prog.stage_idx)
    if same:
        print("Cocok, progress.json tidak perlu diubah.")
    elif "--fix" in argv and res.confident:
        prog.set_position(res.city_no, res.stage_idx)
        prog.save()
        print("progress.json diperbaiki:", prog.describe())
    elif "--fix" in argv:
        print("Tidak diubah karena hasilnya masih tebakan. Pakai: progress.py set <city> <stage>")
    else:
        print("Berbeda. Jalankan dengan --fix untuk memperbaiki progress.json.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
