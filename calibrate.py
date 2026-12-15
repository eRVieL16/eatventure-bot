"""
Kalibrasi visual Eatventure Bot (tidak mengklik apa pun).

Menangkap window scrcpy, lalu menggambar di atas screenshot:
  - Forbidden zone (merah) + FORBIDDEN_CLICK area (merah putus-putus)
  - Titik klik dari config (biru, berlabel)
  - Zona deteksi badge red icon new level / upgrade (kuning)
  - Garis MAX_SEARCH_Y (ungu)
  - Red icon yang terdeteksi (hijau = akan diklik, abu-abu = dibuang filter)
  - Grid koordinat tiap 50 px
Hasil: logs/calibration.png (diperbesar 2x).

Cara pakai: buka game + scrcpy, lalu jalankan
    .venv\\Scripts\\python.exe calibrate.py
Koordinat di gambar = koordinat yang dipakai config.py (relatif ke client window).
"""
import logging
from pathlib import Path

import cv2

import config
from bot import EatventureBot

SCALE = 2
RED_ICONS = ["RedIcon", "RedIcon2", "RedIcon3", "RedIcon4", "RedIcon5", "RedIcon6",
             "RedIcon7", "RedIcon8", "RedIcon9", "RedIcon10", "RedIcon11", "RedIconNoBG"]

CLICK_POINTS = ["IDLE_CLICK_POS", "UPGRADE_POS", "NEW_LEVEL_POS", "STATS_UPGRADE_BUTTON_POS",
                "NEW_LEVEL_BUTTON_POS", "STATS_UPGRADE_POS", "SCROLL_START_POS", "SCROLL_END_POS"]


def zones():
    return {f"Z{i}": (getattr(config, f"FORBIDDEN_ZONE_{i}_X_MIN"), getattr(config, f"FORBIDDEN_ZONE_{i}_X_MAX"),
                      getattr(config, f"FORBIDDEN_ZONE_{i}_Y_MIN"), getattr(config, f"FORBIDDEN_ZONE_{i}_Y_MAX"))
            for i in range(1, 6)}


def detect_red_icons(bot, shot):
    lim = shot[:config.MAX_SEARCH_Y, :]
    det = {}
    for n in RED_ICONS:
        if n not in bot.templates:
            continue
        t, m = bot.templates[n]
        for conf, x, y in bot.image_matcher.find_all_templates(
                lim, t, mask=m, threshold=config.RED_ICON_THRESHOLD, min_distance=80, template_name=n):
            for (px, py) in det:
                if abs(x - px) < 10 and abs(y - py) < 10:
                    det[(px, py)].append(conf)
                    break
            else:
                det[(x, y)] = [conf]
    return det


def draw(bot, shot):
    S = SCALE
    img = cv2.resize(shot, (shot.shape[1] * S, shot.shape[0] * S), interpolation=cv2.INTER_NEAREST)
    h, w = shot.shape[:2]
    font = cv2.FONT_HERSHEY_SIMPLEX

    def p(x, y):
        return int(x * S), int(y * S)

    def label(text, x, y, color):
        (tw, th), _ = cv2.getTextSize(text, font, 0.38, 1)
        x0, y0 = p(x, y)
        x0 = min(max(0, x0), img.shape[1] - tw - 2)
        cv2.rectangle(img, (x0, y0 - th - 3), (x0 + tw + 2, y0 + 2), (0, 0, 0), -1)
        cv2.putText(img, text, (x0 + 1, y0), font, 0.38, color, 1, cv2.LINE_AA)

    # grid
    for yy in range(0, h, 50):
        cv2.line(img, p(0, yy), p(w, yy), (200, 200, 200), 1)
        cv2.putText(img, str(yy), (2, yy * S + 12), font, 0.35, (255, 0, 255), 1)
    for xx in range(0, w, 50):
        cv2.line(img, p(xx, 0), p(xx, h), (200, 200, 200), 1)
        cv2.putText(img, str(xx), (xx * S + 2, 12), font, 0.35, (255, 0, 255), 1)

    # MAX_SEARCH_Y
    cv2.line(img, p(0, config.MAX_SEARCH_Y), p(w, config.MAX_SEARCH_Y), (255, 0, 255), 2)
    label(f"MAX_SEARCH_Y={config.MAX_SEARCH_Y}", 120, config.MAX_SEARCH_Y - 2, (255, 0, 255))

    # forbidden zones
    for name, (x0, x1, y0, y1) in zones().items():
        cv2.rectangle(img, p(x0, y0), p(x1, y1), (0, 0, 255), 2)
        label(name, x0 + 2, y0 + 10, (80, 80, 255))
    fx0, fx1, fy0 = config.FORBIDDEN_CLICK_X_MIN, config.FORBIDDEN_CLICK_X_MAX, config.FORBIDDEN_CLICK_Y_MIN
    for xx in range(fx0, fx1, 6):
        cv2.line(img, p(xx, fy0), p(min(xx + 3, fx1), fy0), (0, 0, 255), 2)

    # red icon badge zones
    for name, pre in [("NEW_LEVEL badge", "NEW_LEVEL_RED_ICON"), ("UPGRADE badge", "UPGRADE_RED_ICON")]:
        x0, x1 = getattr(config, f"{pre}_X_MIN"), getattr(config, f"{pre}_X_MAX")
        y0, y1 = getattr(config, f"{pre}_Y_MIN"), getattr(config, f"{pre}_Y_MAX")
        cv2.rectangle(img, p(x0, y0), p(x1, y1), (0, 255, 255), 2)
        label(name, x0, y0 - 2, (0, 255, 255))

    # click points
    for i, name in enumerate(CLICK_POINTS):
        x, y = getattr(config, name)
        cv2.drawMarker(img, p(x, y), (255, 160, 0), cv2.MARKER_CROSS, 18, 2)
        label(f"{i + 1}", x + 4, y - 4, (255, 200, 0))

    # detected red icons
    for (x, y), confs in detect_red_icons(bot, shot).items():
        valid = len(confs) >= config.RED_ICON_MIN_MATCHES
        cx, cy = x + config.RED_ICON_OFFSET_X, y + config.RED_ICON_OFFSET_Y
        blocked = (bot._is_in_any_forbidden_zone(x, y) or bot.mouse_controller.is_in_forbidden_zone(cx, cy))
        color = (0, 220, 0) if valid and not blocked else (150, 150, 150)
        cv2.circle(img, p(x, y), 10 * S // 2 + 4, color, 2)
        if valid and not blocked:
            cv2.drawMarker(img, p(cx, cy), color, cv2.MARKER_TILTED_CROSS, 12, 2)
        print(f"  red icon ({x},{y}) matches={len(confs)} -> {'DIKLIK di (%d,%d)' % (cx, cy) if valid and not blocked else 'dibuang'}")

    # upgrade station button
    if "upgradeStation" in bot.templates:
        t, m = bot.templates["upgradeStation"]
        f, c, x, y = bot.image_matcher.find_template(
            shot[:config.MAX_SEARCH_Y], t, mask=m, threshold=config.UPGRADE_STATION_THRESHOLD,
            check_color=config.UPGRADE_STATION_COLOR_CHECK)
        if f:
            th, tw = t.shape[:2]
            cv2.rectangle(img, p(x - tw // 2, y - th // 2), p(x + tw // 2, y + th // 2), (255, 255, 0), 2)
            label(f"upgradeStation {c:.2f}", x - tw // 2, y - th // 2 - 2, (255, 255, 0))

    # legend
    legend = [f"{i + 1}: {n} {getattr(config, n)}" for i, n in enumerate(CLICK_POINTS)]
    pad = 16
    out = cv2.copyMakeBorder(img, 0, pad * (len(legend) + 2), 0, 0, cv2.BORDER_CONSTANT, value=(30, 30, 30))
    for i, line in enumerate(legend):
        cv2.putText(out, line, (6, img.shape[0] + pad * (i + 1)), font, 0.42, (255, 200, 0), 1, cv2.LINE_AA)
    cv2.putText(out, "merah=forbidden  kuning=zona badge  hijau=icon yg diklik  abu=dibuang",
                (6, img.shape[0] + pad * (len(legend) + 1)), font, 0.42, (220, 220, 220), 1, cv2.LINE_AA)
    return out


def main():
    logging.basicConfig(level=logging.WARNING)
    bot = EatventureBot()
    shot = bot.window_capture.capture()
    print(f"Client area: {shot.shape[1]}x{shot.shape[0]}")
    out = draw(bot, shot)
    Path(config.LOGS_DIR).mkdir(exist_ok=True)
    path = Path(config.LOGS_DIR) / "calibration.png"
    cv2.imwrite(str(path), out)
    print(f"Tersimpan: {path.absolute()}")


if __name__ == "__main__":
    main()
