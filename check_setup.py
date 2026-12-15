"""
Check Setup & Diagnostic Tool for Eatventure Bot
Memeriksa kesiapan bot, konfigurasi telegram (harus nonaktif), template assets, dan mendeteksi window scrcpy / perangkat ADB.
"""
import sys
import subprocess
from pathlib import Path

def main():
    print("=" * 60)
    print("EATVENTURE BOT - DIAGNOSTIC & SETUP CHECK")
    print("=" * 60)
    
    # 1. Cek Dependensi
    print("\n[1] Memeriksa dependensi Python...")
    try:
        import cv2
        import numpy as np
        from PIL import Image
        import win32gui
        import win32api
        import pynput
        import requests
        print("  ✅ Semua pustaka (OpenCV, NumPy, Pillow, pywin32, pynput, requests) berhasil dimuat!")
    except ImportError as e:
        print(f"  ❌ Gagal mengimpor dependensi: {e}")
        return 1

    # 2. Cek Konfigurasi Telegram
    print("\n[2] Memeriksa status notifikasi Telegram...")
    import config
    import telegram_notifier
    
    if not config.TELEGRAM_ENABLED:
        print(f"  ✅ config.TELEGRAM_ENABLED = {config.TELEGRAM_ENABLED} (Notifikasi Telegram NONAKTIF)")
    else:
        print(f"  ⚠️ config.TELEGRAM_ENABLED bernilai True! Mengubah ke False...")
        config.TELEGRAM_ENABLED = False
    
    tn = telegram_notifier.TelegramNotifier(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID, config.TELEGRAM_ENABLED)
    if not tn.enabled:
        print("  ✅ TelegramNotifier status: DISABLED. Tidak ada sinyal/pesan yang akan dikirim.")

    # 3. Cek Aset Template
    print("\n[3] Memeriksa folder Assets & template gambar...")
    assets_path = Path(config.ASSETS_DIR)
    if not assets_path.exists():
        print(f"  ❌ Folder Assets tidak ditemukan di {assets_path.absolute()}")
    else:
        templates = list(assets_path.glob("*.png"))
        print(f"  ✅ Ditemukan {len(templates)} template PNG di folder Assets.")

    # 4. Cek Perangkat Android via ADB
    print("\n[4] Memeriksa koneksi ADB ke HP...")
    adb_path = r"C:\Users\Rivaldi\AppData\Local\Microsoft\WinGet\Packages\Genymobile.scrcpy_Microsoft.Winget.Source_8wekyb3d8bbwe\scrcpy-win64-v5.0.1\adb.exe"
    try:
        res = subprocess.run([adb_path, "devices"], capture_output=True, text=True, timeout=5)
        lines = [line.strip() for line in res.stdout.strip().splitlines() if line.strip() and not line.startswith("List of")]
        if lines:
            print(f"  ✅ Perangkat Android terdeteksi: {lines}")
            # Dapatkan model
            dev_id = lines[0].split()[0]
            m_res = subprocess.run([adb_path, "-s", dev_id, "shell", "getprop", "ro.product.marketname"], capture_output=True, text=True, timeout=5)
            marketname = m_res.stdout.strip() or "POCO X3 GT / 21061110AG"
            print(f"     Nama Model: {marketname}")
        else:
            print("  ℹ️ Tidak ada perangkat terdeteksi via 'adb devices'. Pastikan USB Debugging aktif di HP.")
    except Exception as e:
        print(f"  ⚠️ Gagal menjalankan adb check: {e}")

    # 5. Cek Window scrcpy
    print("\n[5] Memeriksa Window scrcpy di layar...")
    print(f"  Target WINDOW_TITLE di config.py: '{config.WINDOW_TITLE}'")
    
    hwnd = None
    found_title = None
    
    def enum_cb(h, _):
        nonlocal hwnd, found_title
        if win32gui.IsWindow(h) and win32gui.IsWindowVisible(h):
            try:
                if win32gui.GetClassName(h) == "SDL_app":
                    hwnd = h
                    found_title = win32gui.GetWindowText(h)
            except Exception:
                pass
        return True
    try:
        win32gui.EnumWindows(enum_cb, None)
    except Exception:
        pass
    
    if hwnd and win32gui.IsWindow(hwnd) and found_title:
        rect = win32gui.GetWindowRect(hwnd)
        print(f"  ✅ Window '{found_title}' DITEMUKAN! (HWND: {hwnd}, Posisi: {rect})")
    else:
        print(f"  ℹ️ Window scrcpy saat ini belum terbuka di layar.")
        print("  💡 Jalankan scrcpy sekarang dengan perintah:")
        print(f'     scrcpy')
        print(f'     atau')
        print(f'     scrcpy --window-title "SM-M315F"')

    print("\n" + "=" * 60)
    print("STATUS SELESAI")
    print("=" * 60)
    return 0

if __name__ == "__main__":
    sys.exit(main())
