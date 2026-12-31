# Window Configuration
# WINDOW_TITLE: The exact title of the scrcpy window (visible at the top of the window)
# Device terdeteksi: POCO X3 GT (21061110AG)
WINDOW_TITLE = "21061110AG"
WINDOW_WIDTH = 300 * 1.2
WINDOW_HEIGHT = 650 * 1.2

# Detection Thresholds
MATCH_THRESHOLD = 0.98
RED_ICON_THRESHOLD = 0.93
RED_ICON_MIN_MATCHES = 2
STATS_RED_ICON_THRESHOLD = 0.92
SEARCH_INTERVAL = 0.5
CLICK_DELAY = 0.1
CYCLE_DELAY = 0.15

# Progress (loop besar)
# Posisi awal dipakai HANYA jika progress.json belum ada. Setelah itu ubah lewat:
#   .venv\Scripts\python.exe progress.py set <city> <stage>
START_CITY_NO = 8      # Beirut (nomor city naik terus lintas putaran: 68, 128, ...)
START_STAGE = 7        # 1-based: stage 7 = Mezze Bar
PROGRESS_FILE = "progress.json"

# Locator (OCR Windows): baca nama restoran/city dari menu Renovate/Fly
LOCATE_ON_START = True         # saat bot mulai: cocokkan progress.json dengan layar, perbaiki jika YAKIN
VERIFY_ARRIVAL = True          # setelah pindah stage: cek nama restoran di dialog Open

# Cara mengerjakan stage:
#   "tall"    -> satu makanan sampai MAX, dari termurah ke termahal, memakai profil (tall_runner.py)
#   "generic" -> bot lama: scan red icon di seluruh layar
#   "ab"      -> bergantian per stage, untuk membandingkan waktunya (tuning_report.py)
STAGE_RUNNER = "tall"
TALL_MAX_WAIT = 15             # detik tanpa naik level sebelum makanan berikutnya dikerjakan dulu
TALL_HOLD_STEP = 8             # detik maksimal sekali tahan (di sela-selanya Supervisor cek Renovate/Fly)
TALL_OPEN_BOXES = False         # buka peti kayu di lantai? Isinya bisa chef tambahan; False = biarkan tertutup
STATS_BADGE_ROI = (268, 650, 310, 684)  # badge merah di tombol Upgrades kanan bawah

# Tuning per jenis stage (tuning.py): "tuned", "base" (perilaku lama), atau "ab" (bergantian per stage)
TUNING_MODE = "tuned"

# Recorder profil restoran (langkah 3): peta + posisi station -> profiles/<restoran>.json
RECORD_PROFILES = True
RECORD_SCAN_DELAY = 25         # detik setelah stage mulai sebelum peta dipindai (biar dialog/popup selesai)

# Pindah stage: Renovate (stage biasa, tombol palu) dan Fly (stage terakhir, tombol pesawat)
FLY_CHECK_INTERVAL = 120       # detik antar pengecekan menu pesawat (tanpa badge)
RENOVATE_CHECK_INTERVAL = 90   # detik antar pengecekan menu Renovate (tanpa badge)
FLY_FIRST_CHECK_AFTER = 15     # detik setelah stage mulai sebelum menu pertama kali dicek
ADVANCE_BADGE_INTERVAL = 3     # detik antar cek badge merah di tombol kiri bawah (murah)
ADVANCE_RETRY_AFTER = 15       # detik jeda jika menu dibuka tapi tombolnya belum aktif
ADVANCE_BADGE_ROI = (30, 648, 80, 690)  # x0, y0, x1, y1: pojok kanan atas tombol kiri bawah
ADVANCE_MENU_STUCK_AFTER = 3   # detik; menu masih terbuka setelah klik = tidak bereaksi
RENOVATE_BUTTON_POS = (171, 520)  # tombol harga di menu Renovate
FLY_MENU_OPEN_DELAY = 1.2      # tunggu animasi menu terbuka
FLY_WAIT_TIMEOUT = 60          # detik menunggu tombol Open/unlock setelah klik Fly
FLY_PAUSE_IF_UNSURE = True     # jeda bot jika setelah Fly tidak yakin sudah pindah city
FLY_BUTTON_POS = (171, 494)    # tombol "Fly" di menu pesawat
FLY_MENU_CLOSE_POS = (277, 216)  # tombol X merah menu pesawat
FLY_MENU_PANEL_PROBE = (75, 450)  # titik putih di panel menu (untuk cek menu terbuka)
FLY_READY_MIN_SATURATION = 60  # tombol abu-abu (terkunci) ~0, tombol berwarna jauh di atas
FLY_OPEN_THRESHOLD = 0.93      # tombol Open di dialog kedatangan (terukur 0.973; NEW_LEVEL_THRESHOLD 0.98 terlalu ketat)

# Directory Paths
TEMPLATES_DIR = "templates"
ASSETS_DIR = "Assets"
LOGS_DIR = "logs"
SCREENSHOTS_DIR = "screenshots"

# Debug and Visualization Settings
DEBUG = True
SAVE_SCREENSHOTS = False

# ShowForbiddenArea: Enables a visual overlay showing forbidden zones in red
# When True, displays red rectangles over areas where the bot won't click
# Useful for debugging and visualizing the forbidden zones configuration
ShowForbiddenArea = False

# Telegram Bot Configuration
# TELEGRAM_ENABLED: Master switch to enable/disable all Telegram notifications
# Set to True if you want to receive any Telegram messages from the bot
TELEGRAM_ENABLED = False

# TELEGRAM_BOT_TOKEN: Your Telegram bot API token from @BotFather
# To get one: Message @BotFather on Telegram, use /newbot command
TELEGRAM_BOT_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN_HERE"

# TELEGRAM_CHAT_ID: Your Telegram chat ID to receive messages
# To get it: Message your bot, then visit: https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates
# Look for "chat":{"id": YOUR_CHAT_ID in the response
TELEGRAM_CHAT_ID = "YOUR_TELEGRAM_CHAT_ID_HERE"

# Game Element Detection
MAX_SEARCH_Y = 660

# Click Positions (relative to window)
# Dikalibrasi 2026-12-15 untuk POCO X3 GT (1080x2400) di window 360x780 -> client 342x733.
# Bottom bar tombol: y 668-712 (tengah 690). Pesawat x 15-60, Upgrade x 282-327.
UPGRADE_POS = (305, 690)
NEW_LEVEL_POS = (37, 690)
REDICON_CHECK_POS = (60, 704)
LEVEL_TRANSITION_POS = (183, 561)
IDLE_CLICK_POS = (15, 390)
INIT_CLICK_POS = (180, 472)
STATS_UPGRADE_POS = (270, 304)
STATS_UPGRADE_BUTTON_POS = (305, 690)
SCROLL_START_POS = (170, 380)
SCROLL_END_POS = (170, 200)
NEW_LEVEL_BUTTON_POS = (37, 690)

# Template Matching Settings
UPGRADE_STATION_THRESHOLD = 0.8
UPGRADE_STATION_COLOR_CHECK = True
BOX_THRESHOLD = 0.97
UNLOCK_THRESHOLD = 0.9
NEW_LEVEL_THRESHOLD = 0.98

# Bot Behavior Configuration
RED_ICON_CYCLE_COUNT = 3
STATS_UPGRADE_CLICK_COUNT = 20
STATS_UPGRADE_CLICK_DELAY = 0.01
UPGRADE_HOLD_DURATION = 3.5
SCROLL_UP_CYCLES = 3

# Red Icon Detection Offsets
RED_ICON_OFFSET_X = 10
RED_ICON_OFFSET_Y = 10

# Red Icon Detection Zones
NEW_LEVEL_RED_ICON_X_MIN = 12
NEW_LEVEL_RED_ICON_X_MAX = 24
NEW_LEVEL_RED_ICON_Y_MIN = 660
NEW_LEVEL_RED_ICON_Y_MAX = 675

UPGRADE_RED_ICON_X_MIN = 276
UPGRADE_RED_ICON_X_MAX = 300
UPGRADE_RED_ICON_Y_MIN = 655
UPGRADE_RED_ICON_Y_MAX = 680

# State Machine Settings
STATE_DELAY = 0.05
MAX_SCROLL_CYCLES = 5

# Forbidden Zones Configuration
# General forbidden click area (bottom bar middle buttons)
FORBIDDEN_CLICK_X_MIN = 60
FORBIDDEN_CLICK_X_MAX = 280
FORBIDDEN_CLICK_Y_MIN = 660

# Zone 1: Right side menu area
FORBIDDEN_ZONE_1_X_MIN = 290
FORBIDDEN_ZONE_1_X_MAX = 350
FORBIDDEN_ZONE_1_Y_MIN = 93
FORBIDDEN_ZONE_1_Y_MAX = 410   # ikon event kelima (29 Des 2026) sampai y ~408

# Zone 2: Left side top menu area
FORBIDDEN_ZONE_2_X_MIN = 0
FORBIDDEN_ZONE_2_X_MAX = 60
FORBIDDEN_ZONE_2_Y_MIN = 50
FORBIDDEN_ZONE_2_Y_MAX = 200

# Zone 3: Left side bottom menu area
FORBIDDEN_ZONE_3_X_MIN = 0
FORBIDDEN_ZONE_3_X_MAX = 60
FORBIDDEN_ZONE_3_Y_MIN = 590
FORBIDDEN_ZONE_3_Y_MAX = 667

# Zone 4: Top center notification area
FORBIDDEN_ZONE_4_X_MIN = 145
FORBIDDEN_ZONE_4_X_MAX = 200
FORBIDDEN_ZONE_4_Y_MIN = 65
FORBIDDEN_ZONE_4_Y_MAX = 110

# Zone 5: Bottom navigation bar
FORBIDDEN_ZONE_5_X_MIN = 55
FORBIDDEN_ZONE_5_X_MAX = 285
FORBIDDEN_ZONE_5_Y_MIN = 658
FORBIDDEN_ZONE_5_Y_MAX = 733
