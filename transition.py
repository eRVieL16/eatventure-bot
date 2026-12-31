"""
Transition: pindah ke stage berikutnya lewat tombol kiri bawah (NEW_LEVEL_BUTTON_POS).

- Stage biasa  : tombol palu -> menu "Renovate" (restoran sekarang -> berikutnya, bayar koin).
- Stage terakhir: tombol pesawat -> menu "Fly to <city>" (semua station harus level max).

Alur keduanya sama:
  1. klik idle (tutup panel), klik tombol kiri bawah
  2. baca menu: tombol aksi abu-abu = terkunci -> tutup menu (X)
  3. tombol berwarna = aktif -> klik
  4. menu masih terbuka setelah klik (koin kurang?) -> tutup, NOT_READY
  5. tunggu dialog "Open"/unlock restoran/city baru -> klik sampai tertutup -> DONE
  6. tidak muncul dalam FLY_WAIT_TIMEOUT -> simpan screenshot, UNSURE (Supervisor menjeda bot)

Badge merah di tombol kiri bawah = tanda menu kemungkinan siap (dicek murah tiap beberapa detik).
Warna dibaca dari piksel (koordinat client 342x733, dikalibrasi 2026-12-16 di POCO X3 GT).
"""
import logging
import time
from datetime import datetime
from pathlib import Path

import cv2

import config
import panel_reader

logger = logging.getLogger(__name__)

LOCKED, READY, NO_MENU = "LOCKED", "READY", "NO_MENU"
DONE, NOT_READY, UNSURE = "DONE", "NOT_READY", "UNSURE"
FLOWN = DONE  # nama lama

FLY, RENOVATE = "fly", "renovate"
OPEN_BUTTON_Y = (434, 462)      # tombol Open restoran baru / city baru (sama persis di 114 kedatangan)
_LABEL = {FLY: "Fly", RENOVATE: "Renovate"}

BADGE_TEMPLATES = ["RedIcon", "RedIcon2", "RedIcon3", "RedIcon4", "RedIcon5", "RedIcon6",
                   "RedIcon7", "RedIcon8", "RedIcon9", "RedIcon10", "RedIcon11", "RedIconNoBG"]


def _region(img, center, half):
    x, y = center
    hx, hy = half
    return img[max(0, y - hy):y + hy, max(0, x - hx):x + hx]


def _button_pos(kind):
    return config.FLY_BUTTON_POS if kind == FLY else config.RENOVATE_BUTTON_POS


def read_menu(img, kind=FLY):
    """Klasifikasi screenshot (BGR, koordinat client): NO_MENU, LOCKED, atau READY."""
    close = _region(img, config.FLY_MENU_CLOSE_POS, (8, 8)).reshape(-1, 3).mean(0)
    panel = _region(img, config.FLY_MENU_PANEL_PROBE, (12, 8)).reshape(-1, 3).mean(0)
    b, g, r = close
    close_is_red = r > 200 and g < 160 and b < 160
    panel_is_white = panel.min() > 215
    if not (close_is_red and panel_is_white):
        return NO_MENU

    btn = _region(img, _button_pos(kind), (30, 9))
    hsv = cv2.cvtColor(btn, cv2.COLOR_BGR2HSV).reshape(-1, 3)
    sat, val = float(hsv[:, 1].mean()), float(hsv[:, 2].mean())
    return READY if (sat > config.FLY_READY_MIN_SATURATION and val > 120) else LOCKED


def read_fly_menu(img):
    return read_menu(img, FLY)


ARRIVAL_POLL = 0.2       # detik antar pengecekan dialog Open setelah klik Renovate/Fly
STABLE_GAP = 0.15        # detik antar dua gambar untuk memastikan tombol sudah diam


class TransitionController:
    def __init__(self, bot):
        self.bot = bot
        self.mc = bot.mouse_controller
        self.debug_dir = Path(config.LOGS_DIR) / "fly"
        self.last_arrival_img = None

    def _capture(self):
        img = self.bot.window_capture.capture()
        self.mc.hwnd = self.bot.window_capture.hwnd
        return img

    def _save(self, img, tag):
        self.debug_dir.mkdir(parents=True, exist_ok=True)
        path = self.debug_dir / f"{datetime.now():%Y%m%d_%H%M%S}_{tag}.png"
        cv2.imwrite(str(path), img)
        return path

    def _find(self, img, name, threshold):
        if name not in self.bot.templates:
            return None
        t, m = self.bot.templates[name]
        found, conf, x, y = self.bot.image_matcher.find_template(img, t, mask=m, threshold=threshold, template_name=name)
        return (x, y, conf) if found else None

    # ---------- badge ----------
    def badge_visible(self, img=None):
        """Badge merah di pojok kanan atas tombol kiri bawah (palu/pesawat)."""
        img = self._capture() if img is None else img
        x0, y0, x1, y1 = config.ADVANCE_BADGE_ROI
        roi = img[y0:y1, x0:x1]
        for name in BADGE_TEMPLATES:
            if name not in self.bot.templates:
                continue
            t, _ = self.bot.templates[name]
            if t.shape[0] > roi.shape[0] or t.shape[1] > roi.shape[1]:
                continue
            if self._find(roi, name, config.RED_ICON_THRESHOLD):
                return True
        return False

    # ---------- menu ----------
    def check_and_advance(self, kind):
        """Buka menu kiri bawah; jalankan Renovate/Fly jika aktif. Return DONE / NOT_READY / UNSURE."""
        label = _LABEL[kind]
        self.mc.click(*config.IDLE_CLICK_POS)
        time.sleep(0.3)
        self.mc.click(*config.NEW_LEVEL_BUTTON_POS)
        img, state = self._opened_menu(kind)
        logger.info(f"[{label}] Menu: {state}")

        if state == NO_MENU:
            # Menu tidak terbuka (popup lain?) -> jangan klik apa-apa lagi, coba lain kali
            self._save(img, f"{kind}_no_menu")
            if not panel_reader.in_game(img):
                return NOT_READY                # iklan/aplikasi lain: Supervisor menunggu game kembali
            self.mc.click(*config.IDLE_CLICK_POS)
            return NOT_READY
        if state == LOCKED:
            self.mc.click(*config.FLY_MENU_CLOSE_POS)
            time.sleep(0.3)
            return NOT_READY

        before = self._save(img, f"{kind}_ready")
        logger.info(f"[{label}] Tombol AKTIF -> klik (screenshot: {before})")
        self.mc.click(*_button_pos(kind))
        return self._wait_arrival(kind)

    def _opened_menu(self, kind):
        """Tunggu menu terbuka. Tombol aktif di 2 gambar berturut-turut = langsung lanjut; selain itu
        tunggu sampai FLY_MENU_OPEN_DELAY, karena di tengah animasi menu bisa salah terbaca."""
        deadline = time.monotonic() + config.FLY_MENU_OPEN_DELAY
        time.sleep(0.4)
        prev = None
        while True:
            img = self._capture()
            state = read_menu(img, kind)
            if (state == READY and prev == READY) or time.monotonic() >= deadline:
                return img, state
            prev = state
            time.sleep(STABLE_GAP)

    def check_and_fly(self):
        return self.check_and_advance(FLY)

    # ---------- dialog Open ----------
    def _find_open_dialog(self, img, strict=False):
        """Tombol Open/unlock di dialog restoran/city baru. Return (x, y, nama) atau None.
        Menu Renovate/Fly (X merah + panel putih) bukan dialog kedatangan: tombol harganya
        mirip template unlock, jadi diabaikan."""
        if read_menu(img, RENOVATE) != NO_MENU:
            return None
        hit = self._find(img[:config.MAX_SEARCH_Y, :], "newLevel", config.FLY_OPEN_THRESHOLD)
        if hit and self._is_dialog_button(img, hit, strict):
            return hit[0], hit[1], "Open"
        hit = self._find(img, "unlock", config.UNLOCK_THRESHOLD)
        if hit and self._is_dialog_button(img, hit, strict):
            return hit[0], hit[1], "unlock"
        return None

    @staticmethod
    def _is_dialog_button(img, hit, strict=False):
        """Dialog kedatangan selalu di tengah layar (terukur x 171-178). Tombol upgrade di panel
        makanan dan latar biru (laut) juga mirip template-nya; bedanya, panel makanan punya ujung lancip di bawah."""
        if abs(hit[0] - 171) > 25:
            return False
        # di tengah stage, tombol biru tawaran iklan juga mirip (kejadian nyata: y 473 memutar iklan)
        if strict and min(abs(hit[1] - y) for y in OPEN_BUTTON_Y) > 6:
            return False
        pn = panel_reader.read_panel(img)
        return not (pn and panel_reader.tip_visible(img, pn) and abs(pn.x - hit[0]) <= 14 and abs(pn.y - hit[1]) <= 14)

    def _stable_dialog(self, first, strict=False):
        """Tunggu dialog selesai beranimasi: posisi tombol sama di 2 capture berturut-turut.
        Dianggap hilang hanya jika 2 capture berturut-turut tidak menemukannya."""
        prev, gone = first, 0
        for _ in range(12):
            time.sleep(STABLE_GAP)
            cur = self._find_open_dialog(self._capture(), strict)
            if cur is None:
                gone += 1
                if gone >= 2:
                    return None
                continue
            gone = 0
            if abs(cur[0] - prev[0]) <= 3 and abs(cur[1] - prev[1]) <= 3:
                return cur
            prev = cur
        return prev

    def dismiss_arrival_dialog(self, first_img=None, attempts=3, strict=True):
        """Tutup dialog "Open"/unlock (restoran/city baru) jika ada. strict: hanya di posisi yang sudah
        terukur; dilonggarkan hanya tepat setelah Renovate/Fly, saat dialog itu memang ditunggu.
        Return True jika dialog ada lalu tertutup, False jika tidak ada atau gagal ditutup."""
        img = first_img if first_img is not None else self._capture()
        hit = self._find_open_dialog(img, strict)
        if hit is None:
            return False
        for attempt in range(1, attempts + 1):
            hit = self._stable_dialog(hit, strict)
            if hit is None:
                return True
            x, y, name = hit
            if attempt == 1:
                self.last_arrival_img = self._capture()   # untuk cek nama restoran (locator)
            logger.info(f"[Transition] Tombol {name} ({x}, {y}) -> klik (percobaan {attempt})")
            self.mc.click(x, y)
            after, hit = self._after_open(strict)
            if hit is None:
                self._save(after, "arrived")
                logger.info("[Transition] Dialog tertutup, stage dimulai")
                return True
        self._save(self._capture(), "dialog_still_open")
        return False

    def _after_open(self, strict):
        """Setelah klik Open: selesai begitu dialog hilang di 2 gambar berturut-turut, paling lama 1 detik."""
        deadline = time.monotonic() + 1.0
        time.sleep(0.3)
        gone = 0
        while True:
            img = self._capture()
            hit = self._find_open_dialog(img, strict)
            gone = 0 if hit else gone + 1
            if gone >= 2 or time.monotonic() >= deadline:
                return img, hit
            time.sleep(STABLE_GAP)

    def _wait_arrival(self, kind):
        label = _LABEL[kind]
        start = time.monotonic()
        deadline = start + config.FLY_WAIT_TIMEOUT
        last_save = 0.0
        time.sleep(1.0)             # menu Renovate/Fly masih menutup, tombol harganya mirip tombol unlock
        if read_menu(self._capture(), kind) == READY:       # normalnya sudah tertutup: klik tadi tidak bereaksi
            logger.info(f"[{label}] Tombol belum bereaksi -> klik lagi")
            self.mc.click(*_button_pos(kind))
            start = time.monotonic()
            time.sleep(1.0)
        while time.monotonic() < deadline:
            time.sleep(ARRIVAL_POLL)
            img = self._capture()
            if self._find_open_dialog(img):
                if not self.dismiss_arrival_dialog(first_img=img, strict=False):
                    logger.warning(f"[{label}] Restoran baru sudah terbuka, tapi dialog Open belum "
                                   f"tertutup; bot akan mencoba lagi lewat state WAIT_FOR_UNLOCK")
                return DONE

            # menu masih terbuka beberapa detik setelah klik -> tombol tidak bereaksi (koin kurang?)
            if time.monotonic() - start >= config.ADVANCE_MENU_STUCK_AFTER and read_menu(img, kind) != NO_MENU:
                self._save(img, f"{kind}_no_effect")
                logger.info(f"[{label}] Menu masih terbuka setelah klik, tutup dan coba lain kali")
                self.mc.click(*config.FLY_MENU_CLOSE_POS)
                time.sleep(0.3)
                return NOT_READY

            now = time.monotonic()
            if now - last_save >= 5:
                self._save(img, f"{kind}_waiting")
                last_save = now

        path = self._save(self._capture(), f"{kind}_unsure")
        logger.warning(f"[{label}] Setelah klik, tombol Open/unlock tidak muncul dalam "
                       f"{config.FLY_WAIT_TIMEOUT}s. Screenshot: {path}")
        return UNSURE


FlyController = TransitionController  # nama lama
