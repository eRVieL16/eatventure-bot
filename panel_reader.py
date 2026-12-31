"""
Baca panel station dan badge dari satu screenshot, lewat warna piksel (tanpa template).

Panel station di game selalu menempel pada ikon makanannya: pusat tombol harga berada
BUTTON_DY px di atas ikon, dan x-nya dijepit supaya panel tidak keluar layar. Jadi begitu posisi
ikon di peta diketahui, posisi tombol pasti (button_for).

read_panel(img) -> Panel atau None
  kind : "food" (Level N + nama makanan) atau "unlock" (petak yang belum dibuka)
  state: BUY (tombol biru), POOR (abu-abu + harga, koin kurang), MAX (abu-abu tanpa warna)

Koordinat client 342x733, warna BGR diukur dari logs/live_test (2026-12-15).
"""
import difflib
import re
from dataclasses import dataclass

import cv2
import numpy as np

import config

BUY, POOR, MAX = "BUY", "POOR", "MAX"
FOOD, UNLOCK = "food", "unlock"

BUTTON_DY = 47                    # ikon makanan ada segini di bawah pusat tombol
BUTTON_X_MIN, BUTTON_X_MAX = 87, 256
HALF_W = 60
PANEL_Y0, PANEL_Y1 = 72, 655      # di bawah ini ada bar tombol yang warnanya sama

BADGE_TAP = 10                    # ikon = pusat badge + 10px (sama dengan RED_ICON_OFFSET)
BADGE_Y0, BADGE_Y1 = 78, 650
# badge "!" menempel di tombol UI ini, bukan di station: (x0, y0, x1, y1)
UI_ZONES = [(0, 50, 62, 235), (286, 50, 342, 415), (0, 590, 62, 660)]


@dataclass
class Panel:
    kind: str
    state: str
    x: int
    y: int


def button_for(sx, sy):
    """Posisi tombol harga untuk ikon di layar (sx, sy)."""
    return int(min(BUTTON_X_MAX, max(BUTTON_X_MIN, sx))), int(sy - BUTTON_DY)


# Bar bawah game berwarna biru di titik-titik ini, juga saat digelapkan oleh dialog
BAR_Y, BAR_X = 706, (20, 70, 124, 218, 236, 322)


def in_game(img):
    """Layar HP sedang menampilkan game (bukan iklan, telepon, atau aplikasi lain)?"""
    if img is None or img.shape[0] <= BAR_Y or img.shape[1] <= BAR_X[-1]:
        return False
    hsv = cv2.cvtColor(img[BAR_Y:BAR_Y + 1], cv2.COLOR_BGR2HSV)[0]
    return sum(98 <= int(hsv[x][0]) <= 112 and hsv[x][1] > 110 for x in BAR_X) >= 5


def _blue(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    return cv2.inRange(hsv, (95, 130, 170), (112, 255, 255))


def _gray(img):
    return cv2.inRange(img, (200, 200, 200), (208, 208, 208))


def _white(patch):
    return patch.size > 0 and float((patch.min(axis=2) > 225).mean()) > 0.8


def button_is_blue(img, x, y):
    """Cek cepat di posisi yang sudah diketahui (dipakai saat tombol ditahan)."""
    roi = img[max(0, y - 16):y + 16, max(0, x - 50):x + 50]
    return roi.size > 0 and float((_blue(roi) > 0).mean()) > 0.35


def _classify(img, x, y):
    """Panel dengan tombol berpusat di (x, y): jenis dan status."""
    roi = img[y - 17:y + 9, x - 50:x + 50]
    if button_is_blue(img, x, y):
        state = BUY
    else:
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        colored = int(((hsv[:, :, 1] > 90) & (hsv[:, :, 2] > 90)).sum())
        state = POOR if colored >= 25 else MAX      # MAX: hanya teks putih di atas abu-abu
    # panel makanan tinggi (~150px), panel Unlock cuma judul + tombol. Tepi panel makanan putih tanpa putus;
    # satu garis putih di latar (mis. bingkai truk) tidak cukup. Area di atas bar level yang dicek. Ikon UI juga putih, jadi sisi itu dilewati.
    sides = [(a, b) for a, b in ((-62, -54), (54, 62)) if not in_ui(x + (a + b) // 2, y - 85)]
    kind = FOOD if any(_white(img[max(0, y - 95):y - 75, max(0, x + a):x + b]) for a, b in sides) else UNLOCK
    return Panel(kind, state, x, y)


def row_is_blue(img, x, y):
    """Tombol beli kecil di daftar Upgrades (stats) aktif?"""
    roi = img[y - 12:y + 10, x - 38:x - 30]      # tepi kiri tombol: bebas dari teks harga
    return roi.size > 0 and float((_blue(roi) > 0).mean()) > 0.6


def read_panel(img):
    best = None
    for mask in (_blue(img), _gray(img)):
        mask[:PANEL_Y0] = 0
        mask[PANEL_Y1:] = 0
        n, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=4)
        for i in range(1, n):
            x0, y0, w, h, area = stats[i]
            if not (80 <= w <= 126 and 26 <= h <= 48 and area > 0.5 * w * h):
                continue
            # tepi kanan tombol tidak pernah tertutup tombol UI kiri, jadi pusat dihitung dari sana
            x, y = int(x0 + w - HALF_W), int(y0 + 21)
            if x < 60 or x + 62 >= img.shape[1]:
                x = int(x0 + w // 2)
            under = img[y + 25:y + 28, max(0, x - 20):x + 50]
            if not _white(under):
                continue
            if best is None or area > best[0]:
                best = (area, x, y)
    return None if best is None else _classify(img, best[1], best[2])


def points_to(img, panel, sx):
    """Ujung lancip di bawah panel menunjuk ikon di x = sx? Dua makanan yang bersebelahan bisa punya
    panel di posisi layar yang sama; hanya ujung ini yang membedakan pemiliknya."""
    roi = img[panel.y + 33:panel.y + 36, max(0, int(sx) - 3):int(sx) + 4]
    return roi.size > 0 and float((roi.min(axis=2) > 225).mean()) > 0.6


def tip_visible(img, panel):
    """Ada ujung lancip yang terlihat di mana pun di bawah panel? (bisa tertutup efek/asap)"""
    row = img[panel.y + 33:panel.y + 36, max(0, panel.x - 66):panel.x + 67].min(axis=2) > 225
    run = best = 0
    for white in row.all(axis=0):
        run = run + 1 if white else 0
        best = max(best, run)
    return 7 <= best <= 30


def covers(panel, x, y):
    """Titik layar (x, y) tertutup panel, jadi ketukan di sana tidak sampai ke station."""
    return abs(x - panel.x) < 75 and panel.y - 130 < y < panel.y + 38


def in_ui(x, y):
    return any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in UI_ZONES)


def find_badges(img, whole_map=False):
    """Badge merah panah (bisa dibeli) -> [(x, y)] posisi ikon (titik ketuk).
    whole_map: img adalah panorama restoran (tidak ada tombol UI), bukan screenshot."""
    mask = cv2.inRange(img, (60, 70, 235), (115, 105, 255))
    if not whole_map:
        mask[:BADGE_Y0] = 0
        mask[BADGE_Y1:] = 0
    n, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    out = []
    for i in range(1, n):
        x0, y0, w, h, area = stats[i]
        if not (13 <= w <= 24 and 13 <= h <= 24 and abs(w - h) <= 4):
            continue
        core = img[y0 + h // 4:y0 + h - h // 4, x0 + w // 4:x0 + w - w // 4]
        white = float((core.min(axis=2) > 215).mean())
        # kepala panah >= 7px, tanda "!" (tombol menu/event) dan benda merah lain <= 5px
        inner = img[y0 + 2:y0 + h - 2, x0 + 2:x0 + w - 2]
        widest = int((inner.min(axis=2) > 170).sum(axis=1).max())
        if widest < 6 or not (0.15 <= white <= 0.8 and 0.4 <= area / (w * h) <= 0.85):
            continue
        cx, cy = int(x0 + w // 2), int(y0 + h // 2)
        if whole_map or not in_ui(cx, cy):
            out.append((cx + BADGE_TAP, cy + BADGE_TAP))
    return out


def has_badge(img, x0, y0, x1, y1):
    """Ada badge merah di area kecil ini? (mis. tombol Upgrades kanan bawah)"""
    m = cv2.inRange(img[y0:y1, x0:x1], (60, 70, 235), (115, 105, 255))
    return int((m > 0).sum()) >= 60


# ---- nama makanan ----
def title_crop(img, panel):
    """Area nama makanan di panel (baris abu-abu di bawah 'Level N')."""
    y1 = max(0, panel.y - 82)
    return img[max(0, panel.y - 118):y1, max(0, panel.x - 62):panel.x + 62]


ALIASES = {"cheddar": "Cheese"}      # nama di game yang berbeda dari mapping.py


def _norm(s):
    return re.sub(r"[^a-z]", "", s.lower())


def match_food(lines, foods):
    """Cocokkan teks OCR ke daftar makanan restoran. None jika tidak yakin."""
    best, score = None, 0.0
    for ln in lines:
        t = _norm(ln)
        if len(t) < 3 or t.startswith("level"):
            continue
        if ALIASES.get(t) in foods:
            return ALIASES[t]
        for f in foods:
            r = difflib.SequenceMatcher(None, t, _norm(f)).ratio()
            if r > score:
                best, score = f, r
    return best if score >= 0.7 else None


CRATE_MATCH = 0.75                # peti asli terukur 0.75-0.9; lantai dan panel tidak pernah sampai segini
_crates = []


def find_crates(img):
    """Peti kayu tertutup di layar: daftar (x, y) pusat tutupnya."""
    if not _crates:
        for name in ("box1", "box3", "box4"):       # box5 (peti berkilau) juga cocok dengan lantai kosong
            _crates.append(cv2.imread(f"{config.ASSETS_DIR}/{name}.png")[3:-3, 3:-3, :3])
    hits = []
    for t in _crates:
        r = cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED)
        hits += [(float(r[y, x]), int(x + t.shape[1] // 2), int(y + t.shape[0] // 2))
                 for y, x in zip(*np.where(r >= CRATE_MATCH))]
    found = []
    for _, x, y in sorted(hits, reverse=True):
        if all(abs(x - a) > 20 or abs(y - b) > 20 for a, b in found):
            found.append((x, y))
    return found
