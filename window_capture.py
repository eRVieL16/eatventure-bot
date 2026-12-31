import win32gui
import win32ui
import win32con
import win32api
import win32process
import ctypes
import subprocess
import time
import shutil
import numpy as np
from PIL import Image, ImageGrab
import logging
import threading

logger = logging.getLogger(__name__)

ctypes.windll.shcore.SetProcessDpiAwareness(2)

SCRCPY_FALLBACK_PATH = r"C:\Users\Rivaldi\AppData\Local\Microsoft\WinGet\Packages\Genymobile.scrcpy_Microsoft.Winget.Source_8wekyb3d8bbwe\scrcpy-win64-v5.0.1\scrcpy.exe"
ADB_FALLBACK_PATH = r"C:\Users\Rivaldi\AppData\Local\Microsoft\WinGet\Packages\Genymobile.scrcpy_Microsoft.Winget.Source_8wekyb3d8bbwe\scrcpy-win64-v5.0.1\adb.exe"


class WindowCapture:
    def __init__(self, window_title, target_width=800, target_height=600):
        self.window_title = window_title
        self.hwnd = None
        self.target_width = target_width
        self.target_height = target_height
        self.find_window()
        self.resize_window()
    
    def _search_hwnd(self):
        """Hanya mencari window video scrcpy asli yang memiliki Win32 class 'SDL_app'."""
        found_hwnds = []
        def enum_cb(h, _):
            if win32gui.IsWindow(h) and win32gui.IsWindowVisible(h):
                try:
                    class_name = win32gui.GetClassName(h)
                except Exception:
                    class_name = ""
                if class_name == "SDL_app":
                    title = win32gui.GetWindowText(h)
                    found_hwnds.append((h, title))
            return True
        try:
            win32gui.EnumWindows(enum_cb, None)
        except Exception:
            pass

        if found_hwnds:
            return found_hwnds[0]
        return None, None

    def _is_process_inaccessible_due_to_admin(self, hwnd):
        """Checks if target SDL_app window runs as Admin while current script is non-Admin."""
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            h_proc = ctypes.windll.kernel32.OpenProcess(0x0400, False, pid)
            if h_proc == 0 and ctypes.GetLastError() == 5:
                return True
            if h_proc:
                ctypes.windll.kernel32.CloseHandle(h_proc)
        except Exception:
            pass
        return False

    def _launch_scrcpy(self):
        scrcpy_bin = shutil.which("scrcpy") or SCRCPY_FALLBACK_PATH
        from pathlib import Path
        scrcpy_dir = str(Path(scrcpy_bin).parent) if scrcpy_bin else None
        logger.info(f"Membuka window scrcpy otomatis ({self.window_title})...")
        try:
            subprocess.Popen(
                [scrcpy_bin, "--window-title", self.window_title],
                cwd=scrcpy_dir
            )
        except Exception as e:
            logger.error(f"Gagal menjalankan scrcpy: {e}")
            return None, None

        for i in range(90):
            time.sleep(0.5)
            hwnd, matched_title = self._search_hwnd()
            if hwnd:
                time.sleep(1.0)
                return hwnd, matched_title
            if (i + 1) % 10 == 0:
                logger.info(f"Menunggu window scrcpy terbuka... ({(i + 1) // 2}s)")
        return None, None

    def find_window(self):
        hwnd, matched_title = self._search_hwnd()

        if not hwnd:
            hwnd, matched_title = self._launch_scrcpy()

        if hwnd:
            if self._is_process_inaccessible_due_to_admin(hwnd):
                logger.warning("Window scrcpy berjalan sebagai Administrator! Meminta izin Administrator untuk Bot agar mouse dapat bergerak...")
                import sys, os
                main_script = os.path.abspath(sys.argv[0])
                ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", sys.executable, subprocess.list2cmdline([main_script, *sys.argv[1:]]), os.getcwd(), 1
                )
                sys.exit(0)

            self.hwnd = hwnd
            self.window_title = matched_title
            logger.info(f"Window scrcpy (SDL_app) ditemukan: '{self.window_title}' (HWND: {self.hwnd})")
            return

        raise Exception(f"Window scrcpy tidak ditemukan! Pastikan HP terhubung via USB dan USB Debugging aktif.")
    
    def resize_window(self):
        if not self.hwnd:
            return
        
        try:
            win32gui.ShowWindow(self.hwnd, win32con.SW_RESTORE)
        except Exception:
            pass

        rect = win32gui.GetWindowRect(self.hwnd)
        x = max(10, rect[0])
        y = max(10, rect[1])
        
        # win32gui.SetWindowPos passes HWND_TOPMOST (-1) as a proper 64-bit handle;
        # ctypes truncated it to 32 bits, so the call silently failed and the window was never resized.
        try:
            win32gui.SetWindowPos(
                self.hwnd, win32con.HWND_TOPMOST, int(x), int(y),
                int(self.target_width), int(self.target_height),
                win32con.SWP_SHOWWINDOW
            )
        except Exception as e:
            logger.error(f"Gagal resize window scrcpy: {e}")
        client = win32gui.GetClientRect(self.hwnd)
        logger.info(f"Window resized to {self.target_width}x{self.target_height} at ({x}, {y}) [Always on Top], client area {client[2]}x{client[3]}")
    
    def get_window_rect(self):
        if not self.hwnd or not win32gui.IsWindow(self.hwnd):
            self.find_window()
            self.resize_window()
        
        rect = win32gui.GetClientRect(self.hwnd)
        x, y = win32gui.ClientToScreen(self.hwnd, (rect[0], rect[1]))
        width = rect[2] - rect[0]
        height = rect[3] - rect[1]
        return x, y, width, height
    
    def capture(self, max_y=None):
        if not self.hwnd or not win32gui.IsWindow(self.hwnd):
            self.find_window()
            self.resize_window()
        
        x, y, width, height = self.get_window_rect()
        
        if max_y:
            height = min(height, max_y)
        
        if width <= 0 or height <= 0:
            return np.zeros((max(1, height), max(1, width), 3), dtype=np.uint8)

        # Gunakan ImageGrab dari koordinat layar client scrcpy agar gambar selalu akurat (tidak hitam pada Direct3D/SDL)
        try:
            pil_img = ImageGrab.grab(bbox=(x, y, x + width, y + height))
            img = np.array(pil_img)
            img = img[:, :, ::-1]  # RGB to BGR
            img = np.ascontiguousarray(img)
            if img.size > 0 and np.max(img) > 0:
                return img
        except Exception as e:
            logger.debug(f"ImageGrab error, fallback to PrintWindow: {e}")

        hwndDC = win32gui.GetWindowDC(self.hwnd)
        mfcDC = win32ui.CreateDCFromHandle(hwndDC)
        saveDC = mfcDC.CreateCompatibleDC()
        
        saveBitMap = win32ui.CreateBitmap()
        saveBitMap.CreateCompatibleBitmap(mfcDC, width, height)
        saveDC.SelectObject(saveBitMap)
        
        result = ctypes.windll.user32.PrintWindow(self.hwnd, saveDC.GetSafeHdc(), 3)
        
        bmpinfo = saveBitMap.GetInfo()
        bmpstr = saveBitMap.GetBitmapBits(True)
        img = np.frombuffer(bmpstr, dtype=np.uint8)
        img.shape = (height, width, 4)
        
        win32gui.DeleteObject(saveBitMap.GetHandle())
        saveDC.DeleteDC()
        mfcDC.DeleteDC()
        win32gui.ReleaseDC(self.hwnd, hwndDC)
        
        img = img[:, :, :3]
        img = np.ascontiguousarray(img)
        
        return img
    
    def is_window_active(self):
        return win32gui.IsWindow(self.hwnd) if self.hwnd else False


class ForbiddenAreaOverlay:
    def __init__(self, target_hwnd, forbidden_zones):
        self.target_hwnd = target_hwnd
        self.forbidden_zones = forbidden_zones
        self.overlay_hwnd = None
        self.running = False
        self.thread = None
        
    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._create_overlay, daemon=True)
            self.thread.start()
            logger.info("Forbidden area overlay started")
    
    def stop(self):
        self.running = False
        if self.overlay_hwnd:
            try:
                win32gui.DestroyWindow(self.overlay_hwnd)
            except:
                pass
            self.overlay_hwnd = None
        logger.info("Forbidden area overlay stopped")
    
    def _create_overlay(self):
        try:
            wc = win32gui.WNDCLASS()
            wc.lpfnWndProc = self._wnd_proc
            wc.lpszClassName = "ForbiddenAreaOverlay"
            wc.hCursor = win32gui.LoadCursor(0, win32con.IDC_ARROW)
            wc.hbrBackground = win32gui.GetStockObject(win32con.NULL_BRUSH)
            
            try:
                class_atom = win32gui.RegisterClass(wc)
            except Exception as e:
                pass
            
            target_rect = win32gui.GetClientRect(self.target_hwnd)
            target_pos = win32gui.ClientToScreen(self.target_hwnd, (0, 0))
            width = target_rect[2] - target_rect[0]
            height = target_rect[3] - target_rect[1]
            
            self.overlay_hwnd = win32gui.CreateWindowEx(
                win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT | win32con.WS_EX_TOPMOST | win32con.WS_EX_TOOLWINDOW,
                "ForbiddenAreaOverlay",
                "Forbidden Area Overlay",
                win32con.WS_POPUP,
                target_pos[0], target_pos[1],
                width, height,
                0, 0, 0, None
            )
            
            win32gui.SetLayeredWindowAttributes(
                self.overlay_hwnd,
                0,
                128,
                win32con.LWA_ALPHA
            )
            
            win32gui.ShowWindow(self.overlay_hwnd, win32con.SW_SHOW)
            win32gui.UpdateWindow(self.overlay_hwnd)
            
            self._draw_zones()
            
            last_pos = target_pos
            while self.running:
                try:
                    new_pos = win32gui.ClientToScreen(self.target_hwnd, (0, 0))
                    if new_pos != last_pos:
                        last_pos = new_pos
                        win32gui.SetWindowPos(
                            self.overlay_hwnd,
                            win32con.HWND_TOPMOST,
                            new_pos[0], new_pos[1],
                            width, height,
                            win32con.SWP_SHOWWINDOW
                        )
                        self._draw_zones()
                    
                except Exception as e:
                    logger.error(f"Error in overlay update loop: {e}")
                    break
                
                import time
                time.sleep(0.1)
                
        except Exception as e:
            logger.error(f"Failed to create overlay window: {e}")
        finally:
            self.running = False
    
    def _draw_zones(self):
        if not self.overlay_hwnd:
            return
            
        try:
            hdc = win32gui.GetDC(self.overlay_hwnd)
            
            red_brush = win32gui.CreateSolidBrush(win32api.RGB(255, 0, 0))
            
            for x_min, x_max, y_min, y_max in self.forbidden_zones:
                old_brush = win32gui.SelectObject(hdc, red_brush)
                
                win32gui.Rectangle(hdc, int(x_min), int(y_min), int(x_max), int(y_max))
                
                win32gui.SelectObject(hdc, old_brush)
            
            win32gui.DeleteObject(red_brush)
            win32gui.ReleaseDC(self.overlay_hwnd, hdc)
            
        except Exception as e:
            logger.error(f"Error drawing zones: {e}")
    
    def _wnd_proc(self, hwnd, msg, wparam, lparam):
        if msg == win32con.WM_PAINT:
            hdc, ps = win32gui.BeginPaint(hwnd)
            
            red_brush = win32gui.CreateSolidBrush(win32api.RGB(255, 0, 0))
            
            for x_min, x_max, y_min, y_max in self.forbidden_zones:
                old_brush = win32gui.SelectObject(hdc, red_brush)
                win32gui.Rectangle(hdc, int(x_min), int(y_min), int(x_max), int(y_max))
                win32gui.SelectObject(hdc, old_brush)
            
            win32gui.DeleteObject(red_brush)
            win32gui.EndPaint(hwnd, ps)
            return 0
        elif msg == win32con.WM_DESTROY:
            win32gui.PostQuitMessage(0)
            return 0
        return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

