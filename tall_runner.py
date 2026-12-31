"""
TallRunner: selesaikan stage dengan metode "tall" memakai profil restoran.

Satu makanan di-upgrade sampai MAX, baru pindah ke makanan berikutnya, dari yang termurah ke
termahal (urutan makanan di mapping.py = urutan harga). Bot tidak men-scan layar untuk mencari
pekerjaan: posisi station di peta diketahui dari profil, dan posisi tombol upgrade dihitung dari
posisi station (panel_reader.button_for).

Satu step():
  1. pilih makanan termurah yang belum MAX
  2. scroll langsung ke station itu, ketuk, baca panel
  3. BUY  -> tahan tombol sampai abu-abu
     POOR -> panel dibiarkan terbuka; sambil menunggu koin: beli stats, buka box
     MAX  -> tandai selesai, lanjut ke makanan berikutnya
Kalau satu makanan tidak naik level selama TALL_MAX_WAIT detik (harga berikutnya terlalu jauh),
makanan termurah berikutnya dikerjakan dulu selama selang yang sama, lalu kembali lagi.

Restoran baru: peta dipindai dulu (ProfileRecorder), station ditemukan dari badge merah, nama
makanan dibaca sekali dengan OCR, lalu semuanya disimpan di profiles/<restoran>.json.
Jika peta tidak bisa dipakai, bot lama (GenericStageRunner) bekerja sementara.
"""
import logging
import math
import time
from contextlib import contextmanager
from pathlib import Path

import cv2

import config
import mapping
import ocr
import panel_reader as pr
import scroll_tracker as st
import transition
import profile_recorder
from profile_recorder import MERGE_PX, merge_station, save_profile

logger = logging.getLogger(__name__)

ALL_MAXED = "ALL_MAXED"
VERSION = "tall1"

SCREEN_H = 733
TAP_Y = 480                 # station digeser ke sekitar y ini: jauh dari semua tombol UI
TAP_Y_MAX = 580
RIGHT_TAP_MIN = 482         # station kanan: tombol panelnya harus di bawah ikon event (sampai y ~412)
RIGHT_TAP_Y = 505
KITCHEN_RETRY = 20.0        # detik antar percobaan membuka dapur saat koin masih kurang (badge = langsung dicoba)
CRATE_TRIES = 2             # ketukan maksimal per peti
RETAP_AFTER = 0.35          # detik tanpa panel sebelum diketuk lagi: ketukan pertama sering hanya menutup panel lama
TAP_DOWN = 6                # petak yang belum dibuka ada sedikit di bawah titik ikon makanannya
DRAG_MAX = 330              # px per drag
DRAG_SLOP = 9               # px awal drag yang tidak ikut menggeser peta
DRAG_HOLD = 0.2             # jari diam sebelum dilepas -> tanpa momentum
SWEEP_STEP = 210            # tombol UI menutupi sampai 365px di tepi layar, jadi tiap badge harus dilihat dari 2 posisi
PANEL_TIMEOUT = 0.7
HOLD_POLL = 0.1
WAIT_SLICE = 1.2            # lama menunggu koin per step, supaya Supervisor tetap jalan
STATS_EVERY = 6.0
BOX_EVERY = 12.0
SCAN_TRIES = 2
FALLBACK_SECONDS = 45.0
MAX_MISSES = 3              # ketukan tanpa panel sebelum station dilewati sementara
MISS_COOLDOWN = 30.0
MAX_LOST = 3
BLIND_MAX = 3
DRIFT_MAX = 28              # posisi tersimpan boleh meleset segini, selama panelnya jelas milik station itu
OCR_TRIES = 3
ALIAS_MIN = 20              # beda offset dari perkiraan yang perlu dicurigai (satu petak lantai ~28px)
ALIGN_PX = 4                # beda posisi badge dan posisi tersimpan yang masih wajar
ARRIVAL_GRACE = 12.0        # detik pertama di restoran: game sering belum merespons ketukan
WEAK_SUPPORT = 12
EMPTY_ROUNDS = 2            # putaran sweep tanpa hasil sebelum bot lama dipanggil (badge bisa sedang beranimasi)


def sweep_stops(max_offset):
    """Turun dengan langkah ganda, lalu naik lewat posisi di antaranya."""
    down = list(range(0, max_offset, 2 * SWEEP_STEP)) + [max_offset]
    return down + list(range(SWEEP_STEP, max_offset, 2 * SWEEP_STEP))[::-1]


def tap_y_min(x):
    """Batas atas layar supaya station dan tombolnya tidak tertutup tombol UI."""
    if x >= 225:                            # panelnya akan tertutup ikon event di kanan
        return RIGHT_TAP_MIN
    return 300 if x <= 125 else 270


class TallRunner:
    def __init__(self, bot, recorder, fallback):
        self.bot = bot
        self.mc = bot.mouse_controller
        self.rec = recorder
        self.fallback = fallback            # GenericStageRunner
        self.name = f"tall:{VERSION}"
        self.foods = recorder.profile["foods"]
        self.offset = None
        self.done = set()                   # id station yang MAX / petak yang sudah dibuka
        self.badged = set()                 # id station yang badge-nya pernah terlihat di stage ini
        self.unlocked = set()
        self._named = set()         # station yang panelnya sudah pasti miliknya (pernah di-upgrade / namanya cocok)
        self._ocr_tried = set()
        self.cooldown = {}
        self.misses = {}
        self.miss_streak = 0
        self.last_gain = {}                 # id -> waktu terakhir naik level (atau mulai dikerjakan)
        self.stats = {"holds": 0, "errors": 0, "fallbacks": 0, "reasons": [], "unread": 0, "lost": 0, "rechecks": 0}
        self._proven = None                 # peta yang sudah pernah cocok kuat dengan layar
        self._blind = 0                     # berapa kali berturut-turut peta gagal tapi layar diam
        self._view = None                   # layar saat offset terakhir dipastikan
        self._shifted = {}                  # id -> (y menurut badge, waktu), menunggu terlihat dua kali
        self._pending = []                  # badge baru, menunggu terlihat dua kali
        self._current = None
        self._sweep = 0
        self._sweep_new = False
        self._empty_rounds = 0
        self._first = True
        self._born = time.monotonic()
        self.needs_verify = False           # Supervisor diminta membaca ulang posisi (OCR)
        self._skipped = set()               # id yang dilewati karena panelnya tidak terbuka
        self._retried = False
        self._lost = 0                      # berapa kali berturut-turut layar tidak ada di peta
        self._scan_fails = 0
        self._fallback_until = 0.0
        self._next_stats = 0.0
        self._next_box = 0.0
        self.restaurant = getattr(recorder, "restaurant", None)
        self.waiter_foods = mapping.WAITER_FOODS.get(self.restaurant, ())
        self._kitchen_open = not self.waiter_foods      # makanan yang dibuat chef sudah ada yang terbuka?
        self._kitchen_at = time.monotonic() + ARRIVAL_GRACE     # baru tiba: koin belum cukup untuk dapur
        self._crate_taps = {}               # petak peti di peta -> berapa kali diketuk
        for p in self.points:
            if p.get("type") not in ("food", "tile"):
                # tercatat di kunjungan lama tapi belum dikenal: langsung dicoba sekali, tanpa menunggu badge
                self.badged.add(p["id"])
                self.misses[p["id"]] = MAX_MISSES - 1
        if recorder.pano is not None:
            self._seed_from_pano()

    # ---------- util ----------
    @property
    def points(self):
        return self.rec.profile["stations"]

    @property
    def max_offset(self):
        return max(0, self.rec.pano.shape[0] - SCREEN_H)

    def summary(self):
        """Ringkasan untuk coverage.py."""
        known = self._known_foods()
        maxed = {p["food"] for p in self.points if p.get("food") and p["id"] in self.done}
        return {**self.stats, "known": len(known), "maxed": len(maxed),
                "missing": [f for f in self.foods if f not in known]}

    def _capture(self):
        img = self.bot.window_capture.capture()
        self.mc.hwnd = self.bot.window_capture.hwnd
        return img

    @contextmanager
    def _spend(self, state):
        """Catat waktu ke kolom state yang sepadan di logs/stage_states.csv."""
        t0 = time.monotonic()
        try:
            yield
        finally:
            sm = self.bot.state_machine
            sm.time_in_state[state] += time.monotonic() - t0
            sm.visits[state] += 1

    def _label(self, p):
        return p.get("food") or ("petak unlock" if p.get("type") == "tile" else "belum dikenal")

    # ---------- daftar station ----------
    def _near(self, x, y, radius=MERGE_PX):
        hits = [(math.hypot(p["x"] - x, p["y"] - y), p["id"], p) for p in self.points]
        hits = [h for h in hits if h[0] <= radius]
        return min(hits)[2] if hits else None

    def _add_point(self, x, y):
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        p = {"id": max([q["id"] for q in self.points], default=0) + 1, "x": int(x), "y": int(y),
             "upgrades": 0, "hold_seconds": 0.0, "first_seen": now, "last_seen": now, "button": None}
        self.points.append(p)
        self._sweep_new = True
        return p

    def _seed_from_pano(self):
        added = 0
        for x, y in pr.find_badges(self.rec.pano, whole_map=True):
            if self._near(x, y) is None:
                self.badged.add(self._add_point(x, y)["id"])       # langsung dicoba, tidak menunggu sweep
                added += 1
        if added:
            logger.info(f"[Tall] {added} titik baru dari badge di peta tersimpan")
            save_profile(self.rec.profile)

    def _note_badges(self, img):
        if self.offset is None:
            return
        now, keep = time.monotonic(), []
        for x, sy in pr.find_badges(img):
            y = sy + self.offset
            p = self._near(x, y)
            if p is not None:
                self.badged.add(p["id"])
                if p.get("type") == "food":
                    self.done.discard(p["id"])         # masih bisa di-upgrade = belum MAX
                self._align(p, x, y, now)
                continue
            seen = next((t for px, py, t in self._pending if abs(px - x) <= 6 and abs(py - y) <= 6), None)
            if seen is not None and now - seen >= 0.2:       # diam di tempat = badge station asli
                p = self._add_point(x, y)
                self.badged.add(p["id"])
                logger.info(f"[Tall] Titik baru #{p['id']} di peta ({x}, {y})")
                save_profile(self.rec.profile)
            else:
                keep.append((x, y, seen if seen is not None else now))
        self._pending = keep

    def _align(self, p, x, y, now):
        """Badge menunjukkan posisi station yang sebenarnya: koreksi posisi tersimpan yang meleset,
        jika dua kali terlihat di tempat yang sama. Meleset sedikit saja bisa membuka station sebelahnya."""
        if abs(p["x"] - x) > 8 or abs(p["y"] - y) <= ALIGN_PX:
            self._shifted.pop(p["id"], None)
            return
        y0, t = self._shifted.get(p["id"], (None, now))
        if y0 is None or abs(y0 - y) > 3:
            self._shifted[p["id"]] = (y, now)
        elif now - t >= 0.2:
            logger.info(f"[Tall] Posisi {self._label(p)} (#{p['id']}) disesuaikan dengan badge: y {p['y']} -> {y}")
            p["y"] = int(y)
            self._shifted.pop(p["id"], None)
            save_profile(self.rec.profile)

    def _rank(self, p):
        food = p.get("food")
        return self.foods.index(food) if food in self.foods else len(self.foods)

    def _order(self, p):
        """Termurah dulu, kecuali makanan bar pelayan: dikerjakan setelah semua makanan chef. Sebelum dapur
        terbuka, bar pelayan tetap dikerjakan sebagai sumber koin, sampai ada yang terbeli di dapur."""
        rank = self._rank(p)
        if not self.waiter_foods or not p.get("food"):
            return rank
        if p["food"] in self.waiter_foods:
            return rank + (100 if self._kitchen_open or time.monotonic() >= self._kitchen_at else 0)
        return rank if self._kitchen_open or p["id"] not in self.badged else rank - 100

    def _pick(self):
        """Petak/titik yang bisa dibeli dulu (murah, membuka makanan baru), lalu makanan termurah."""
        now = time.monotonic()
        ready, cooling = [], []
        for p in self.points:
            i = p["id"]
            if i in self.done:
                continue
            is_food = p.get("type") == "food"
            if not is_food and i not in self.badged:
                continue
            key = (1 if is_food else 0, self._order(p), i)
            (ready if self.cooldown.get(i, 0.0) <= now else cooling).append((key, p))
        if ready:
            return min(ready, key=lambda kp: kp[0])[1]
        # semua sedang ditunda: kembali ke makanan termurah yang memang ada
        cooling = [(k, p) for k, p in cooling if k[0] == 1 and self.misses.get(p["id"], 0) < MAX_MISSES]
        return min(cooling, key=lambda kp: kp[0])[1] if cooling else None

    def _known_foods(self):
        return {p["food"] for p in self.points if p.get("food")}

    @property
    def all_maxed(self):
        maxed = {p["food"] for p in self.points if p.get("food") and p["id"] in self.done}
        return maxed >= set(self.foods)

    # ---------- navigasi ----------
    def _drag(self, delta):
        """Geser peta: offset berubah kira-kira sebesar delta (positif = ke bawah)."""
        n = min(DRAG_MAX, abs(delta) + DRAG_SLOP)
        x, mid = config.SCROLL_START_POS[0], 390
        a, b = (mid + n / 2, mid - n / 2) if delta > 0 else (mid - n / 2, mid + n / 2)
        self.mc.drag(x, int(a), x, int(b), duration=0.3, hold_end=DRAG_HOLD)
        moved = (n - DRAG_SLOP) * (1 if delta > 0 else -1)
        return moved

    def _home(self):
        """Ke puncak peta: posisi pasti tanpa perlu mengenali gambar."""
        for _ in range(math.ceil(self.max_offset / (DRAG_MAX - DRAG_SLOP)) + 1):
            self._drag(-DRAG_MAX)
        self.offset = 0
        self._view = self._capture()
        return self._view

    def _believable(self, before, img, off, sup, moved):
        """Pola lantai berulang tiap ~28px, jadi cocokan peta yang lemah bisa meleset beberapa petak.
        Bandingkan dengan layar sebelumnya: offset baru harus lebih cocok daripada geseran yang diharapkan."""
        expected = self.offset + moved
        if before is None or sup >= WEAK_SUPPORT or abs(off - expected) < ALIAS_MIN:
            return True
        return st.similarity(before, img, int(self.offset - off)) > st.similarity(before, img, int(-moved))

    def _false_jump(self, view, img, off):
        """Posisi melompat padahal layar diam: deretan meja yang berulang (tiap ~143px di Mezze Bar) cocok
        juga di tempat lain. Tetap di posisi lama, kecuali peta jelas lebih cocok di posisi baru."""
        if (self.offset is None or view is None or self._proven is not self.rec.pano or self._blind >= BLIND_MAX
                or abs(off - self.offset) < ALIAS_MIN or st.similarity(view, img, 0) < 0.5):
            return False
        old, new = (st.similarity(img, self.rec.pano[o:o + SCREEN_H], 0) if o + SCREEN_H <= len(self.rec.pano)
                    else 0.0 for o in (self.offset, off))
        return new < old + 0.05

    def _read_owner(self, img, pn):
        """Station pemilik panel makanan yang terbuka, menurut nama di panelnya. None jika tidak terbaca."""
        lines = [ln["text"] for ln in ocr.read_lines(pr.title_crop(img, pn))]
        food = pr.match_food(lines, self.foods)
        return next((q for q in self.points if food and q.get("food") == food), None)

    def _offset_by_panel(self, q, pn):
        """Posisi layar jika panel pn milik station q. None jika di luar peta (posisi q tidak bisa dipercaya)."""
        off = int(q["y"] - pn.y - pr.BUTTON_DY)
        return max(0, min(self.max_offset, off)) if -10 <= off <= self.max_offset + 10 else None

    def _locate_by_panel(self, img):
        """Dapur yang penuh makanan dan tertutup panel MAX tidak mirip lagi dengan petanya (kejadian nyata:
        Italiano). Panel yang terbuka menunjukkan posisinya tanpa perlu pulang ke puncak peta."""
        pn = pr.read_panel(img)
        if not pn or pn.kind != pr.FOOD:
            return False
        q = self._read_owner(img, pn)
        off = self._offset_by_panel(q, pn) if q and abs(pr.button_for(q["x"], 0)[0] - pn.x) <= 14 else None
        if off is None:
            return False
        if self.offset is None or abs(off - self.offset) > ALIGN_PX:
            logger.info(f"[Tall] Posisi layar dihitung dari panel {q['food']}: {self.offset} -> {off}")
        self.offset = off
        return True

    def _is_own_panel(self, p, pn):
        """Sebelum mencatat MAX untuk makanan yang belum pernah di-upgrade di sini, cocokkan namanya.
        Nama milik station lain = posisi layar keliru; station itu sekaligus menunjukkan posisi yang benar."""
        if p["id"] in self._named or not p.get("food"):
            return True
        q = self._read_owner(self._capture(), pn)
        off = self._offset_by_panel(q, pn) if q else None
        if q is p or off is None:
            self._named.add(p["id"])            # nama tidak terbaca: percaya posisi seperti biasa
            return True
        self.offset = off
        self._view, self._current = self._capture(), None
        logger.info(f"[Tall] Panel {p['food']} ternyata {q['food']}, posisi layar dibetulkan ke {self.offset}")
        return False

    def _locate(self, img, retry=True):
        view, self._view = self._view, img
        if self.offset is not None:
            off, sup = st.locate(img, self.rec.pano, near=self.offset, tol=60)
            if off is None:
                off, sup = st.locate_near(img, self.rec.pano, self.offset)[0], 0
            if off is not None:
                self._lost = self._blind = 0
                if sup >= WEAK_SUPPORT:
                    self._proven = self.rec.pano
                if self._believable(view, img, off, sup, 0):
                    self.offset = min(off, self.max_offset)
                return img
        off, sup = st.locate(img, self.rec.pano)
        if off is not None and sup >= WEAK_SUPPORT:
            self._proven = self.rec.pano
        elif off is not None:
            off, _ = st.locate_near(img, self.rec.pano, off, tol=20)     # cocokan lemah: pastikan dulu
        if off is not None and self._false_jump(view, img, off):
            self._blind += 1
            return img
        if off is not None:
            self._lost = self._blind = 0
            self.offset = min(off, self.max_offset)
            return img
        if self.offset is not None:
            # layar tidak bergerak sejak posisi terakhir diketahui: pakai posisi itu. Hanya untuk peta yang
            # sudah terbukti cocok, dan dibatasi, supaya peta restoran yang salah cepat ketahuan
            if (view is not None and self._proven is self.rec.pano and self._blind < BLIND_MAX
                    and st.similarity(view, img, 0) >= 0.5):
                self._blind += 1
                return img
            # area polos: percaya hitungan drag selama layar memang mirip peta di posisi itu
            area = self.rec.pano[self.offset:self.offset + SCREEN_H]
            if area.shape == img.shape and st.similarity(img, area, 0) >= 0.5:
                return img
        if self._locate_by_panel(img):
            return img
        if retry:                           # bisa hanya satu gambar peralihan: lihat sekali lagi dulu
            time.sleep(0.3)
            self._view = view               # tetap dibandingkan dengan layar yang terakhir dikenali
            return self._locate(self._capture(), retry=False)
        self._save_miss({"id": "hilang"})
        self._lost, self._blind = self._lost + 1, 0
        logger.info(f"[Tall] Posisi layar tidak dikenali ({self._lost}x), kembali ke puncak peta")
        return self._home()

    def _scroll_to(self, target, img):
        target = max(0, min(self.max_offset, int(target)))
        closed = False
        for _ in range(12):
            delta = target - self.offset
            if abs(delta) < 15:
                break
            moved = self._drag(delta)
            before, img = img, self._capture()
            guess = max(0, min(self.max_offset, self.offset + moved))
            off, sup = st.locate(img, self.rec.pano, near=guess, tol=60)
            if off is None:
                off, sup = st.locate_near(img, self.rec.pano, guess, tol=40)[0], 0
            if off is not None and not self._believable(before, img, off, sup, guess - self.offset):
                off = None
            if off is None:
                dy, _ = st.measure_shift(before, img, "down" if delta > 0 else "up", max_px=DRAG_MAX + 40)
                if dy is None:
                    dy = st.shift_by_overlap(before, img, int(-moved))
                off = guess if dy is None else self.offset - dy
            off = max(0, min(self.max_offset, off))
            stuck = abs(off - self.offset) <= st.STILL_PX
            self.offset, self._view = off, img
            if stuck and closed:
                break
            if stuck:                           # panel yang terbuka menelan drag: tutup, lalu coba sekali lagi
                closed = True
                self._close_panel(pr.read_panel(img))
        return img

    def _goto(self, p, img):
        with self._spend("SCROLL"):
            img = self._locate(img)
            sy = p["y"] - self.offset
            if not tap_y_min(p["x"]) <= sy <= TAP_Y_MAX:
                img = self._scroll_to(p["y"] - (RIGHT_TAP_Y if p["x"] >= 225 else TAP_Y), img)
        self._note_badges(img)
        return img

    # ---------- panel ----------
    def _panel_of(self, img, p, slack=12):
        """Panel yang terbuka di layar, hanya jika memang milik station p."""
        if self.offset is None:
            return None
        bx, by = pr.button_for(p["x"], p["y"] - self.offset)
        pn = pr.read_panel(img)
        if not pn or abs(pn.x - bx) > 14 or abs(pn.y - by) > slack:
            return None
        if pr.points_to(img, pn, p["x"]):
            return pn
        # ujungnya tertutup efek: terima hanya jika tidak ada station lain yang panelnya di posisi ini
        if pr.tip_visible(img, pn):
            return None
        for q in self.points:
            if q is not p:
                qx, qy = pr.button_for(q["x"], q["y"] - self.offset)
                if abs(pn.x - qx) <= 14 and abs(pn.y - qy) <= slack:
                    return None
        return pn

    def _drifted_panel(self, img, p):
        """Panel milik p yang posisinya meleset dari profil (offset peta keliru saat station dicatat)."""
        pn = pr.read_panel(img)
        if not pn or pn.kind != pr.FOOD:
            return None
        bx, by = pr.button_for(p["x"], p["y"] - self.offset)
        miss = abs(pn.y - by)
        if abs(pn.x - bx) > 14 or miss > DRIFT_MAX or not pr.points_to(img, pn, p["x"]):
            return None
        for q in self.points:
            if q is not p and abs(q["x"] - p["x"]) <= 14 and abs(pn.y - (q["y"] - self.offset - pr.BUTTON_DY)) <= miss:
                return None                     # lebih cocok dengan station lain
        return pn

    def _close_panel(self, pn):
        """Ketuk tepi kiri layar untuk menutup panel. Titik idle biasa bisa jatuh di panel itu sendiri
        (panel station paling kiri), dan ketukan di sana diabaikan game."""
        x, y = config.IDLE_CLICK_POS
        if pn and abs(x - pn.x) < 90 and pn.y - 140 < y < pn.y + 55:
            y = pn.y + 70 if pn.y + 70 <= 580 else max(245, pn.y - 160)
        self.mc.click(x, y)
        time.sleep(0.25)

    def _uncover(self, p):
        """Panel lain yang masih terbuka bisa menutupi station p: tutup dulu sebelum mengetuk."""
        for _ in range(2):
            pn = pr.read_panel(self._capture())
            if not pn or not pr.covers(pn, p["x"], p["y"] - self.offset):
                return
            self._close_panel(pn)

    def _open(self, p):
        """Buka panel station p. Return Panel atau None."""
        img = self._capture()
        if self._current == p["id"]:
            pn = self._panel_of(img, p)
            if pn:
                self._note_badges(img)
                return pn
        self._current = p["id"]
        img = self._goto(p, img)
        pn = self._panel_of(img, p)
        if pn:
            return pn
        with self._spend("CLICK_RED_ICON"):
            self._uncover(p)
            self.mc.click(p["x"], p["y"] - self.offset + TAP_DOWN)
            slack = 12 if p.get("food") else 25
            retap, deadline, prev = time.monotonic() + RETAP_AFTER, time.monotonic() + PANEL_TIMEOUT, None
            while time.monotonic() < deadline:
                img = self._capture()
                if retap and time.monotonic() >= retap and pr.read_panel(img) is None:
                    self.mc.click(p["x"], p["y"] - self.offset + TAP_DOWN)
                    retap, deadline = None, time.monotonic() + PANEL_TIMEOUT
                    continue
                pn = self._panel_of(img, p, slack) or self._drifted_panel(img, p)
                if pn and prev and abs(pn.y - prev.y) <= 1 and pn.state == prev.state:
                    y = int(pn.y + pr.BUTTON_DY + self.offset)
                    if p.get("food") and abs(y - p["y"]) > 12:
                        logger.info(f"[Tall] Posisi {p['food']} dikoreksi: y {p['y']} -> {y}")
                        p["y"] = y
                        save_profile(self.rec.profile)
                    return pn
                prev = pn
                time.sleep(0.05)
        return None

    def _identify(self, p, pn):
        """Baca nama makanan sekali. Return False jika titik ini kembar dari station lain."""
        for i in range(OCR_TRIES):          # nama bisa sedang tertutup efek atau animasi
            if i:
                time.sleep(0.3)
            lines = [ln["text"] for ln in ocr.read_lines(pr.title_crop(self._capture(), pn))]
            food = pr.match_food(lines, self.foods)
            if food is not None:
                break
        if food is None:
            logger.info(f"[Tall] Nama makanan titik #{p['id']} tidak terbaca: {lines}")
            self.stats["unread"] += 1
            p["type"] = "food"              # tetap dikerjakan, tapi setelah makanan yang dikenal
            return True
        twin = next((q for q in self.points if q is not p and q.get("food") == food), None)
        if twin is not None:
            i, y = twin["id"], int(pn.y + pr.BUTTON_DY + self.offset)
            if i in self._skipped or self.misses.get(i):
                # posisi lama gagal dibuka, yang ini baru saja terbukti benar
                logger.info(f"[Tall] Posisi {food} (#{i}) diganti dari titik #{p['id']}: y {twin['y']} -> {y}")
                twin["x"], twin["y"] = p["x"], y
                self._skipped.discard(i)
                self.misses.pop(i, None)
                self.cooldown.pop(i, None)
            logger.info(f"[Tall] Titik #{p['id']} = {food}, sama dengan #{twin['id']}, dibuang")
            self.points.remove(p)
            save_profile(self.rec.profile)
            return False
        p["food"], p["type"] = food, "food"
        p["y"] = int(pn.y + pr.BUTTON_DY + self.offset)
        logger.info(f"[Tall] Titik #{p['id']} = {food} (urutan harga {self._rank(p) + 1}/{len(self.foods)})")
        save_profile(self.rec.profile)
        return True

    # ---------- aksi ----------
    def _hold(self, p, pn):
        with self._spend("HOLD_UPGRADE_STATION"):
            t0 = time.monotonic()
            off_count = 0
            self.mc.press(pn.x, pn.y)
            try:
                while time.monotonic() - t0 < config.TALL_HOLD_STEP and self.bot.running:
                    time.sleep(HOLD_POLL)
                    off_count = 0 if pr.button_is_blue(self._capture(), pn.x, pn.y) else off_count + 1
                    if off_count >= 2:
                        break
            finally:
                self.mc.release()
            held = time.monotonic() - t0
        self.stats["holds"] += 1
        self._named.add(p["id"])
        self.last_gain[p["id"]] = time.monotonic()
        merge_station([p], p["x"], p["y"], held, (pn.x, pn.y))
        save_profile(self.rec.profile)
        logger.info(f"[Tall] {self._label(p)}: ditahan {held:.1f}s")

    def _stats_due(self, img):
        return time.monotonic() >= self._next_stats and pr.has_badge(img, *config.STATS_BADGE_ROI)

    def _stats(self):
        """Beli stats dari atas selama tombol pertamanya biru (bukan 20 klik buta)."""
        with self._spend("UPGRADE_STATS"):
            self._next_stats = time.monotonic() + STATS_EVERY
            self.mc.click(*config.STATS_UPGRADE_BUTTON_POS)
            time.sleep(0.35)
            bought = idle = 0
            while bought < self.bot.stats_clicks and idle < 3:
                if pr.row_is_blue(self._capture(), *config.STATS_UPGRADE_POS):
                    self.mc.click(*config.STATS_UPGRADE_POS)
                    bought += 1
                    idle = 0
                else:
                    idle += 1
                    time.sleep(0.1)
            self.mc.click(*config.IDLE_CLICK_POS)      # di luar dialog = tutup
            time.sleep(0.2)
            logger.info(f"[Tall] Stats: {bought} klik")

    def _boxes(self, img):
        self._next_box = time.monotonic() + BOX_EVERY
        with self._spend("OPEN_BOXES"):
            pn = pr.read_panel(img)
            for name in ("box1", "box2", "box3", "box4", "box5"):
                if name not in self.bot.templates:
                    continue
                t, m = self.bot.templates[name]
                found, _, x, y = self.bot.image_matcher.find_template(
                    img[:config.MAX_SEARCH_Y], t, mask=m, threshold=config.BOX_THRESHOLD, template_name=name)
                if not found or self.mc.is_in_forbidden_zone(x, y):
                    continue
                if pn and abs(x - pn.x) < 75 and pn.y - 130 < y < pn.y + 45:
                    continue
                self.mc.click(x, y)
                logger.info(f"[Tall] Box dibuka di ({x}, {y})")

    def _waiter_crates(self):
        """Buka peti di area pelayan/tamu yang terlihat. Peti di dapur dibiarkan: isinya chef tambahan."""
        self._next_box = time.monotonic() + BOX_EVERY
        if self.offset is None or self.restaurant not in mapping.SERVING_AREAS:
            return
        with self._spend("OPEN_BOXES"):
            img = self._locate(self._capture())
            pn = pr.read_panel(img)
            for x, y in pr.find_crates(img):
                key = (round(x / 30), round((y + self.offset) / 30))
                if (y > TAP_Y_MAX or x < 52 and y < 260 or self.mc.is_in_forbidden_zone(x, y)
                        or not mapping.in_serving_area(self.restaurant, x, y + self.offset)
                        or pn and abs(x - pn.x) < 75 and pn.y - 160 < y < pn.y + 45
                        or self._crate_taps.get(key, 0) >= CRATE_TRIES):
                    continue
                self._crate_taps[key] = self._crate_taps.get(key, 0) + 1
                self.mc.click(x, y)
                logger.info(f"[Tall] Peti pelayan dibuka di ({x}, {y}), peta y {y + self.offset}")

    def _sweep_step(self):
        """Lihat satu bagian peta berikutnya untuk mencari badge yang belum dikenal."""
        stops = sweep_stops(self.max_offset)
        with self._spend("FIND_RED_ICONS"):
            img = self._locate(self._capture())
            img = self._scroll_to(stops[self._sweep % len(stops)], img)
            self._note_badges(img)
            for _ in range(2):
                time.sleep(0.3)
                self._note_badges(self._capture())
        self._sweep += 1
        if self._sweep % len(stops) == 0:
            self._empty_rounds = 0 if self._sweep_new or self._arriving() else self._empty_rounds + 1
            self._sweep_new = False
            return self._empty_rounds < EMPTY_ROUNDS
        return True

    # ---------- langkah utama ----------
    def _use_fallback(self, why):
        self.stats["fallbacks"] += 1
        self.stats["reasons"].append(why)
        logger.info(f"[Tall] {why} -> bot lama bekerja {FALLBACK_SECONDS:.0f}s")
        self._fallback_until = time.monotonic() + FALLBACK_SECONDS
        self.offset = self._current = None
        self.miss_streak = self._empty_rounds = 0
        self.misses.clear()
        self.cooldown.clear()

    def recheck(self):
        """Semua ditandai MAX tapi Renovate/Fly masih terkunci: periksa ulang tiap makanan."""
        logger.info("[Tall] Menu masih terkunci, status MAX semua makanan diperiksa ulang")
        self.done -= {p["id"] for p in self.points if p.get("type") == "food"}
        self._current = None
        self.stats["rechecks"] += 1

    def reset_view(self):
        """Layar mungkin digeser pengguna selama jeda: posisi scroll dibaca ulang."""
        self._current = self._view = None

    def step(self):
        try:
            return self._step()
        except Exception as e:
            if not pr.in_game(self._capture()):
                # iklan/aplikasi lain muncul di tengah langkah: bukan kesalahan stage ini
                logger.info(f"[Tall] Langkah dibatalkan, layar bukan game ({type(e).__name__})")
                self.reset_view()
                return None
            logger.error(f"[Tall] Error: {e}", exc_info=True)
            self.stats["errors"] += 1
            self._use_fallback("Runner tall error")
            return None

    def _step(self):
        if self._first:
            self._first = False
            if transition.TransitionController(self.bot).dismiss_arrival_dialog():
                return None
        if time.monotonic() < self._fallback_until:
            return self.fallback.step()
        if self.rec.pano is None:
            if self.rec.scan_map():
                self.offset = None
                self._scan_fails = 0
                self._seed_from_pano()
            elif self._buy_open_unlock() or self._arriving():
                time.sleep(0.3)                 # belum bisa dipindai, tapi bukan kegagalan
            else:
                self._scan_fails += 1
                if self._scan_fails >= SCAN_TRIES:
                    self._scan_fails = 0
                    self._use_fallback("Peta belum bisa dipindai")
            return None

        if self._lost >= MAX_LOST:
            # salah restoran, atau peta berubah: cek posisi dulu, lalu (jika restorannya benar) pindai ulang
            self._lost = 0
            self.needs_verify = True
            self.rec.pano = None
            self._scan_fails = 0
            self.stats["lost"] += 1
            return None

        if self.all_maxed:
            return ALL_MAXED
        if config.TALL_OPEN_BOXES and time.monotonic() >= self._next_box:
            self._boxes(self._capture())
        elif time.monotonic() >= self._next_box:
            self._waiter_crates()
        p = self._pick()
        if p is None:
            if self._retry_skipped():
                return None
            if not self._sweep_step():
                self._use_fallback("Tidak ada station yang bisa dikerjakan")
            return None
        return self._work_on(p)

    def _arriving(self):
        return time.monotonic() - self._born < ARRIVAL_GRACE

    def _buy_open_unlock(self):
        """Game kadang membuka sendiri panel Unlock pertama saat tiba; panel itu menutupi peta. Beli saja."""
        img = self._capture()
        pn = pr.read_panel(img)
        if not pn or pn.kind != pr.UNLOCK or pn.state != pr.BUY or not pr.tip_visible(img, pn):
            return False
        logger.info("[Tall] Panel Unlock sudah terbuka saat tiba, langsung dibeli")
        self.mc.click(pn.x, pn.y)
        time.sleep(0.4)
        return True

    def _miss(self, p):
        i = p["id"]
        if self._arriving():
            self._current = None
            self.cooldown[i] = time.monotonic() + 1.5       # sementara itu coba station lain
            time.sleep(0.5)
            return
        tries = 1 if p.get("type") == "tile" else MAX_MISSES
        if p.get("type") != "food" and i in self.unlocked and self.misses.get(i, 0) + 1 >= tries:
            # setelah dibuka tetap tidak ada panel makanan: ini kasir/meja, bukan station
            p["type"] = "tile"
            self.done.add(i)
            save_profile(self.rec.profile)
            return
        self.misses[i] = self.misses.get(i, 0) + 1
        self.miss_streak += 1
        if self.misses[i] >= MAX_MISSES:
            logger.info(f"[Tall] Panel {self._label(p)} (#{i}) tidak terbuka, dilewati sementara")
            self.cooldown[i] = time.monotonic() + MISS_COOLDOWN
            self.badged.discard(i)
            self._skipped.add(i)
            self._view = None               # mungkin offset-nya yang salah: biarkan peta menentukan lagi
            self._save_miss(p)
        elif transition.TransitionController(self.bot).dismiss_arrival_dialog():
            return
        else:
            self._close_panel(None)         # dialog lain (mis. tawaran iklan) ditutup lewat tepi layar
        if self.miss_streak >= 3 * MAX_MISSES:
            self.needs_verify = True
            self.rec.pano = None            # peta tidak cocok lagi dengan layar: pindai ulang
            self._use_fallback("Terlalu banyak ketukan meleset")

    def _save_miss(self, p):
        """Simpan layar saat panel tidak terbuka, supaya penyebabnya bisa diperiksa."""
        name = getattr(self.rec, "restaurant", None)
        if name:
            folder = Path(config.LOGS_DIR, "miss")
            folder.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(folder / f"{profile_recorder.slug(name)}_{p['id']}_{time.strftime('%Y%m%d_%H%M%S')}.png"),
                        self._capture())

    def _retry_skipped(self):
        """Tidak ada pekerjaan lain: coba lagi titik yang tadi dilewati, sekali per putaran."""
        ids = {i for i in self._skipped if i not in self.done}
        if self._retried or not ids:
            return False
        self._retried = True
        self._skipped.clear()
        logger.info(f"[Tall] Coba lagi {len(ids)} titik yang tadi dilewati")
        for i in ids:
            self.cooldown.pop(i, None)
            self.misses.pop(i, None)
        self.badged |= ids
        self.miss_streak = 0
        return True

    def _work_on(self, p):
        i = p["id"]
        pn = self._open(p)
        if pn is None:
            self._miss(p)
            return None
        self.miss_streak = 0
        self.misses.pop(i, None)
        self._skipped.discard(i)
        self._retried = False

        if pn.kind == pr.UNLOCK:
            if pn.state == pr.BUY:
                logger.info(f"[Tall] Unlock {self._label(p)} (#{i})")
                self.mc.click(pn.x, pn.y)
                # ketukan pertama setelah membeli selalu terbuang (41 dari 41 di HP): buang sekarang,
                # bersamaan dengan waktu tunggu, supaya _open cukup sekali ketuk
                time.sleep(0.15)
                self.mc.click(p["x"], p["y"] - self.offset + TAP_DOWN)
                time.sleep(0.3)
                self.unlocked.add(i)
                self.last_gain[i] = time.monotonic()
                self._current = None
                return None
            if p.get("type") != "food":     # petak belum terbeli: jangan ditunggui
                self.cooldown[i] = time.monotonic() + config.TALL_MAX_WAIT
                self.badged.discard(i)
                return None
            if not self._kitchen_open and p["food"] not in self.waiter_foods and any(
                    q.get("food") in self.waiter_foods and q["id"] not in self.done
                    and self.cooldown.get(q["id"], 0.0) <= time.monotonic() for q in self.points):
                self._kitchen_at = time.monotonic() + KITCHEN_RETRY     # cari koin dulu di bar pelayan
                self.badged.discard(i)
                return None
            return self._wait_for_coins(p, pn)

        if not self._kitchen_open and p.get("food") and p["food"] not in self.waiter_foods:
            self._kitchen_open = True
            logger.info(f"[Tall] Dapur terbuka lewat {p['food']}, {', '.join(self.waiter_foods)} dikerjakan terakhir")

        if not p.get("food") and i not in self._ocr_tried:
            self._ocr_tried.add(i)
            if not self._identify(p, pn):
                return None
            return None                     # pilih ulang: urutan harga baru diketahui

        if pn.state == pr.BUY:
            self._hold(p, pn)
            return None
        if pn.state == pr.MAX:
            time.sleep(0.15)
            again = self._panel_of(self._capture(), p)
            if again and again.kind == pr.FOOD and again.state == pr.MAX and self._is_own_panel(p, again):
                self.done.add(i)
                logger.info(f"[Tall] {self._label(p)} MAX ({len(self.done)} selesai)")
            return None
        return self._wait_for_coins(p, pn)

    def _wait_for_coins(self, p, pn):
        now = time.monotonic()
        since = self.last_gain.setdefault(p["id"], now)
        if self._stats_due(self._capture()):
            self._stats()
            return None
        if now - since > config.TALL_MAX_WAIT:
            logger.info(f"[Tall] {self._label(p)}: koin belum cukup setelah {now - since:.0f}s, "
                        f"kerjakan berikutnya dulu")
            self.cooldown[p["id"]] = now + config.TALL_MAX_WAIT
            self.last_gain.pop(p["id"], None)
            if not self._known_foods() >= set(self.foods):
                self._sweep_step()
            return None
        with self._spend("SEARCH_UPGRADE_STATION"):
            deadline = now + WAIT_SLICE
            while time.monotonic() < deadline and self.bot.running:
                time.sleep(HOLD_POLL)
                if pr.button_is_blue(self._capture(), pn.x, pn.y):
                    break
        return None
