"""
Transition: Fly ke city berikutnya saat stage terakhir selesai.

Alur:
  1. klik idle (tutup panel), klik tombol pesawat (NEW_LEVEL_BUTTON_POS)
  2. baca menu "Fly to <city>": tombol Fly abu-abu = terkunci -> tutup menu (X)
  3. tombol Fly berwarna = aktif -> klik Fly
  4. tunggu tombol "Open" (newLevel.png) / "unlock" di city baru -> klik -> FLOWN
  5. tidak ketemu dalam FLY_WAIT_TIMEOUT -> simpan screenshot, UNSURE (Supervisor menjeda bot)

Status warna dibaca dari piksel (koordinat client 342x733, dikalibrasi 2026-12-16 di POCO X3 GT).
"""
import logging
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

import config

logger = logging.getLogger(__name__)

LOCKED, READY, NO_MENU = "LOCKED", "READY", "NO_MENU"
FLOWN, NOT_READY, UNSURE = "FLOWN", "NOT_READY", "UNSURE"


def _region(img, center, half):
    x, y = center
    hx, hy = half
    return img[max(0, y - hy):y + hy, max(0, x - hx):x + hx]


def read_fly_menu(img):
    """Klasifikasi screenshot (BGR, koordinat client): NO_MENU, LOCKED, atau READY."""
    close = _region(img, config.FLY_MENU_CLOSE_POS, (8, 8)).reshape(-1, 3).mean(0)
    panel = _region(img, config.FLY_MENU_PANEL_PROBE, (12, 8)).reshape(-1, 3).mean(0)
    b, g, r = close
    close_is_red = r > 200 and g < 160 and b < 160
    panel_is_white = panel.min() > 215
    if not (close_is_red and panel_is_white):
        return NO_MENU

    btn = _region(img, config.FLY_BUTTON_POS, (30, 9))
    hsv = cv2.cvtColor(btn, cv2.COLOR_BGR2HSV).reshape(-1, 3)
    sat, val = float(hsv[:, 1].mean()), float(hsv[:, 2].mean())
    return READY if (sat > config.FLY_READY_MIN_SATURATION and val > 120) else LOCKED


class FlyController:
    def __init__(self, bot):
        self.bot = bot
        self.mc = bot.mouse_controller
        self.debug_dir = Path(config.LOGS_DIR) / "fly"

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

    def check_and_fly(self):
        """Buka menu pesawat; terbang jika tombol Fly aktif. Return FLOWN / NOT_READY / UNSURE."""
        self.mc.click(*config.IDLE_CLICK_POS)
        time.sleep(0.3)
        self.mc.click(*config.NEW_LEVEL_BUTTON_POS)
        time.sleep(config.FLY_MENU_OPEN_DELAY)

        img = self._capture()
        state = read_fly_menu(img)
        logger.info(f"[Fly] Menu pesawat: {state}")

        if state == NO_MENU:
            # Menu tidak terbuka (popup lain?) -> jangan klik apa-apa lagi, coba lain kali
            self.mc.click(*config.IDLE_CLICK_POS)
            return NOT_READY
        if state == LOCKED:
            self.mc.click(*config.FLY_MENU_CLOSE_POS)
            time.sleep(0.3)
            return NOT_READY

        before = self._save(img, "ready")
        logger.info(f"[Fly] Tombol Fly AKTIF -> terbang (screenshot: {before})")
        self.mc.click(*config.FLY_BUTTON_POS)
        return self._wait_new_city()

    def _wait_new_city(self):
        deadline = time.monotonic() + config.FLY_WAIT_TIMEOUT
        last_save = 0.0
        while time.monotonic() < deadline:
            time.sleep(1.0)
            img = self._capture()
            lim = img[:config.MAX_SEARCH_Y, :]

            hit = self._find(lim, "newLevel", config.NEW_LEVEL_THRESHOLD)
            if hit:
                x, y, conf = hit
                logger.info(f"[Fly] Tombol Open di city baru ({x}, {y}) conf {conf:.2f} -> klik")
                self.mc.click(x, y)
                time.sleep(1.0)
                self._save(self._capture(), "after_open")
                return FLOWN

            hit = self._find(img, "unlock", config.UNLOCK_THRESHOLD)
            if hit:
                x, y, conf = hit
                logger.info(f"[Fly] Tombol unlock di city baru ({x}, {y}) -> klik")
                self.mc.click(x, y)
                time.sleep(0.5)
                self._save(self._capture(), "after_unlock")
                return FLOWN

            now = time.monotonic()
            if now - last_save >= 5:
                self._save(img, "waiting")
                last_save = now

        path = self._save(self._capture(), "unsure")
        logger.warning(f"[Fly] Setelah Fly, tombol Open/unlock tidak muncul dalam "
                       f"{config.FLY_WAIT_TIMEOUT}s. Screenshot: {path}")
        return UNSURE
