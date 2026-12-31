import ctypes
import time
import logging
import win32api
import win32con
import win32gui
import config

logger = logging.getLogger(__name__)


def set_cursor_pos(x, y):
    """Safely move cursor using ctypes to prevent pywintypes.error (0, 'SetCursorPos')"""
    try:
        ctypes.windll.user32.SetCursorPos(int(x), int(y))
    except Exception:
        try:
            win32api.SetCursorPos((int(x), int(y)))
        except Exception:
            pass


class MouseController:
    def __init__(self, hwnd, click_delay=0.1):
        self.hwnd = hwnd
        self.click_delay = click_delay
    
    def is_in_forbidden_zone(self, x, y):
        if (y >= config.FORBIDDEN_CLICK_Y_MIN and 
            config.FORBIDDEN_CLICK_X_MIN <= x <= config.FORBIDDEN_CLICK_X_MAX):
            logger.warning(f"Coordinates ({x}, {y}) blocked - FORBIDDEN_CLICK zone")
            return True
        
        if (config.FORBIDDEN_ZONE_1_Y_MIN <= y <= config.FORBIDDEN_ZONE_1_Y_MAX and
            config.FORBIDDEN_ZONE_1_X_MIN <= x <= config.FORBIDDEN_ZONE_1_X_MAX):
            logger.warning(f"Coordinates ({x}, {y}) blocked - FORBIDDEN_ZONE_1")
            return True
        
        if (config.FORBIDDEN_ZONE_2_Y_MIN <= y <= config.FORBIDDEN_ZONE_2_Y_MAX and
            config.FORBIDDEN_ZONE_2_X_MIN <= x <= config.FORBIDDEN_ZONE_2_X_MAX):
            logger.warning(f"Coordinates ({x}, {y}) blocked - FORBIDDEN_ZONE_2")
            return True
        
        if (config.FORBIDDEN_ZONE_3_Y_MIN <= y <= config.FORBIDDEN_ZONE_3_Y_MAX and
            config.FORBIDDEN_ZONE_3_X_MIN <= x <= config.FORBIDDEN_ZONE_3_X_MAX):
            logger.warning(f"Coordinates ({x}, {y}) blocked - FORBIDDEN_ZONE_3")
            return True
        
        if (config.FORBIDDEN_ZONE_4_Y_MIN <= y <= config.FORBIDDEN_ZONE_4_Y_MAX and
            config.FORBIDDEN_ZONE_4_X_MIN <= x <= config.FORBIDDEN_ZONE_4_X_MAX):
            logger.warning(f"Coordinates ({x}, {y}) blocked - FORBIDDEN_ZONE_4")
            return True
        
        if (config.FORBIDDEN_ZONE_5_Y_MIN <= y <= config.FORBIDDEN_ZONE_5_Y_MAX and
            config.FORBIDDEN_ZONE_5_X_MIN <= x <= config.FORBIDDEN_ZONE_5_X_MAX):
            logger.warning(f"Coordinates ({x}, {y}) blocked - FORBIDDEN_ZONE_5")
            return True
        
        return False
    
    def get_window_position(self):
        if not self.hwnd or not win32gui.IsWindow(self.hwnd):
            def enum_cb(h, _):
                if win32gui.IsWindow(h) and win32gui.IsWindowVisible(h):
                    try:
                        if win32gui.GetClassName(h) == "SDL_app":
                            self.hwnd = h
                    except Exception:
                        pass
                return True
            try:
                win32gui.EnumWindows(enum_cb, None)
            except Exception:
                pass
        x, y = win32gui.ClientToScreen(self.hwnd, (0, 0))
        return x, y
    
    def bring_window_to_front(self):
        """Brings the game window to the foreground and keeps it Always on Top."""
        try:
            if self.hwnd and win32gui.IsWindow(self.hwnd):
                win32gui.ShowWindow(self.hwnd, win32con.SW_RESTORE)
                win32gui.SetWindowPos(
                    self.hwnd, win32con.HWND_TOPMOST, 0, 0, 0, 0,
                    win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_SHOWWINDOW
                )
                logger.info("Brought game window to foreground (Always on Top)")
        except Exception:
            pass
    
    def move_to(self, x, y, relative=True):
        if relative:
            win_x, win_y = self.get_window_position()
            screen_x = win_x + x
            screen_y = win_y + y
        else:
            screen_x = x
            screen_y = y
        
        set_cursor_pos(screen_x, screen_y)
        logger.info(f"Cursor moved to window position ({x}, {y})")
    
    def click(self, x, y, relative=True):
        if relative:
            if self.is_in_forbidden_zone(x, y):
                return
            
            win_x, win_y = self.get_window_position()
            screen_x = win_x + x
            screen_y = win_y + y
        else:
            screen_x = x
            screen_y = y
        
        screen_x, screen_y = int(screen_x), int(screen_y)
        set_cursor_pos(screen_x, screen_y)
        time.sleep(0.02)
        
        try:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, screen_x, screen_y, 0, 0)
            time.sleep(0.02)
        finally:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, screen_x, screen_y, 0, 0)
        
        logger.info(f"Clicked at ({screen_x}, {screen_y})")
        time.sleep(self.click_delay)
    
    def press(self, x, y):
        """Tekan dan tahan di posisi jendela (x, y) sampai release() dipanggil."""
        win_x, win_y = self.get_window_position()
        self._pressed = (int(win_x + x), int(win_y + y))
        set_cursor_pos(*self._pressed)
        time.sleep(0.02)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, *self._pressed, 0, 0)

    def release(self):
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, *self._pressed, 0, 0)
        time.sleep(0.05)

    def double_click(self, x, y, relative=True):
        self.click(x, y, relative)
        time.sleep(0.1)
        self.click(x, y, relative)
    
    def hold_at(self, x, y, duration=2.0, relative=True):
        if relative:
            if self.is_in_forbidden_zone(x, y):
                return
            
            win_x, win_y = self.get_window_position()
            screen_x = win_x + x
            screen_y = win_y + y
        else:
            screen_x = x
            screen_y = y
        
        screen_x, screen_y = int(screen_x), int(screen_y)
        set_cursor_pos(screen_x, screen_y)
        time.sleep(0.02)
        
        try:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, screen_x, screen_y, 0, 0)
            logger.info(f"Holding at ({screen_x}, {screen_y}) for {duration}s")
            time.sleep(duration)
        finally:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, screen_x, screen_y, 0, 0)
        
        time.sleep(self.click_delay)
    
    def drag(self, from_x, from_y, to_x, to_y, duration=0.3, relative=True, hold_end=0.0):
        """hold_end > 0: jari diam sejenak sebelum dilepas -> tanpa momentum (scroll terukur)."""
        if relative:
            win_x, win_y = self.get_window_position()
            screen_from_x = win_x + from_x
            screen_from_y = win_y + from_y
            screen_to_x = win_x + to_x
            screen_to_y = win_y + to_y
        else:
            screen_from_x = from_x
            screen_from_y = from_y
            screen_to_x = to_x
            screen_to_y = to_y
        
        screen_from_x, screen_from_y = int(screen_from_x), int(screen_from_y)
        screen_to_x, screen_to_y = int(screen_to_x), int(screen_to_y)
        
        set_cursor_pos(screen_from_x, screen_from_y)
        time.sleep(0.02)
        
        try:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, screen_from_x, screen_from_y, 0, 0)
            time.sleep(0.02)
            
            steps = 20
            for i in range(steps + 1):
                t = i / steps
                current_x = int(screen_from_x + (screen_to_x - screen_from_x) * t)
                current_y = int(screen_from_y + (screen_to_y - screen_from_y) * t)
                set_cursor_pos(current_x, current_y)
                time.sleep(duration / steps)
            if hold_end > 0:
                time.sleep(hold_end)
        finally:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, screen_to_x, screen_to_y, 0, 0)
        
        logger.info(f"Dragged from ({from_x}, {from_y}) to ({to_x}, {to_y})")
        time.sleep(self.click_delay)
