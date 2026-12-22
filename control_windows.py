"""Windows: mouse, keys and window control for Virtual Mouse (pywin32)."""
import ctypes
import os
import time

import cv2
import win32api
import win32con
import win32gui

NAME = "Windows"
IGNORED_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}
APP_ID = "VirtualMouse.GestureControl"

MOUSEEVENTF_VIRTUALDESK = 0x4000
MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP, XBUTTON1, XBUTTON2 = 0x0080, 0x0100, 1, 2
VK = {"volume_down": 0xAE, "volume_up": 0xAF, "next": 0xB0, "previous": 0xB1, "play_pause": 0xB3}


# ---- app setup ----------------------------------------------------------------
def app_init():
    """Before anything else: its own taskbar entry."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass


def setup():
    """Called when hand control starts. Returns an error message to stop with, or None."""
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # real pixel coordinates on scaled displays
    return None


def camera_backends():
    # Media Foundation gives a steady 30 fps; DirectShow is the fallback
    return [cv2.CAP_MSMF, cv2.CAP_DSHOW]


def double_click_time():
    try:
        return ctypes.windll.user32.GetDoubleClickTime() / 1000.0   # Windows setting (usually 0.5 s)
    except Exception:
        return 0.5


def message_box(text, error=False):
    flags = win32con.MB_OK | (win32con.MB_ICONERROR if error else win32con.MB_ICONINFORMATION)
    win32api.MessageBox(0, text, "Virtual Mouse", flags | win32con.MB_SETFOREGROUND)


_MUTEX = None


def single_instance():
    """True if no other copy of the app is running (two copies would fight over the camera)."""
    import win32event
    import winerror
    global _MUTEX
    _MUTEX = None                           # drop our own handle from an earlier try
    _MUTEX = win32event.CreateMutex(None, False, "Local\\VirtualMouseGestureControl")
    return win32api.GetLastError() != winerror.ERROR_ALREADY_EXISTS


def running_copy(title):
    """(window, process id, frozen?) of the copy that is already open, or None if it has no window."""
    import win32process
    hwnd = win32gui.FindWindow(None, title)
    if not hwnd:
        return None
    return hwnd, win32process.GetWindowThreadProcessId(hwnd)[1], bool(ctypes.windll.user32.IsHungAppWindow(hwnd))


def close_frozen(pid):
    """End a frozen copy of this app. Only ever ends a Python program, and only after you said yes."""
    import win32process
    rights = win32con.PROCESS_TERMINATE | win32con.SYNCHRONIZE | win32con.PROCESS_QUERY_INFORMATION \
        | win32con.PROCESS_VM_READ
    handle = win32api.OpenProcess(rights, False, pid)
    if os.path.basename(win32process.GetModuleFileNameEx(handle, 0)).lower() not in ("python.exe", "pythonw.exe"):
        return False
    win32api.TerminateProcess(handle, 1)
    import win32event
    return win32event.WaitForSingleObject(handle, 5000) == win32event.WAIT_OBJECT_0


def outdated(pid):
    """True if that copy was started before the app's files were last updated."""
    import win32process
    try:
        handle = win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION, False, pid)
        started = win32process.GetProcessTimes(handle)["CreationTime"].timestamp()
        here = os.path.dirname(os.path.abspath(__file__))
        return any(started < os.path.getmtime(os.path.join(here, f))
                   for f in ("virtual_mouse.py", "control_windows.py"))
    except Exception:
        return False


def take_over(title):
    """Another copy is already open: show it, or if it froze offer to close it. True = start here."""
    copy = running_copy(title)
    for _ in range(20):                     # it may still be starting up or closing
        if copy or single_instance():
            break
        time.sleep(0.25)
        copy = running_copy(title)
    else:
        message_box("Virtual Mouse is already running.\n\nLook for its camera window or message.")
        return False
    if copy is None:
        return True                         # it closed in the meantime
    hwnd, pid, frozen = copy
    if not frozen and outdated(pid):            # the app was updated: swap the old copy for this one
        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        for _ in range(24):
            time.sleep(0.25)
            if single_instance():
                return True
    if not frozen:
        try:
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(hwnd)
        except Exception:
            pass                            # Windows may refuse to change the front window
        return False
    yes = win32api.MessageBox(0, "Virtual Mouse is already open but has stopped responding.\n\n"
                              "Close it and start again?", "Virtual Mouse",
                              win32con.MB_YESNO | win32con.MB_ICONQUESTION | win32con.MB_SETFOREGROUND) == win32con.IDYES
    if not yes:
        return False
    try:
        closed = close_frozen(pid)
    except Exception:
        closed = False
    if closed and single_instance():
        return True
    message_box("Could not close it. End 'Python' in Task Manager, then open Virtual Mouse again.", error=True)
    return False


def find_own_window(title):
    return win32gui.FindWindow(None, title) or None


def set_window_icon(hwnd, icon_path):
    """Give the preview window the app icon (title bar and taskbar)."""
    if not os.path.exists(icon_path):
        return
    try:
        for size, which in ((16, win32con.ICON_SMALL), (32, win32con.ICON_BIG)):
            icon = win32gui.LoadImage(0, icon_path, win32con.IMAGE_ICON, size, size, win32con.LR_LOADFROMFILE)
            win32gui.SendMessage(hwnd, win32con.WM_SETICON, which, icon)
    except Exception:
        pass


# ---- mouse and keys -------------------------------------------------------------
def desktop():
    """(left, top, width, height) of the whole desktop: every monitor together."""
    m = win32api.GetSystemMetrics
    w, h = m(78), m(79)                     # SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN
    if w <= 0 or h <= 0:
        return 0, 0, m(0), m(1)             # main screen only
    return m(76), m(77), w, h               # SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN (negative if a monitor
                                            # is left of / above the main one)


_cursor_sent = None


def set_cursor(x, y):
    """Move the cursor with real mouse movement, so icons, buttons and the taskbar react to hovering
    (they ignore a cursor that is merely placed somewhere)."""
    global _cursor_sent
    pos = (int(x), int(y))
    try:
        here = win32api.GetCursorPos()
        if here != pos:
            mouse_move(*pos)
            if _cursor_sent is not None and here != _cursor_sent:
                win32api.SetCursorPos(pos)      # the last move was refused (window running as
                                                # administrator): placing the cursor still works there
        _cursor_sent = pos
    except Exception:
        _cursor_sent = None                     # e.g. the screen is locked


def aim(x, y):
    """Put the cursor exactly here, right now (before pressing a button)."""
    if win32api.GetCursorPos() != (x, y):
        mouse_move(x, y)                        # so what's under it knows the mouse is there ...
        win32api.SetCursorPos((x, y))           # ... and this makes sure of the exact spot


def click(x, y, button="left", double=False):
    aim(x, y)
    if button == "right":
        down, up = win32con.MOUSEEVENTF_RIGHTDOWN, win32con.MOUSEEVENTF_RIGHTUP
    else:
        down, up = win32con.MOUSEEVENTF_LEFTDOWN, win32con.MOUSEEVENTF_LEFTUP
    for n in range(2 if double else 1):
        if n:
            time.sleep(0.05)
        win32api.mouse_event(down, 0, 0, 0, 0)
        win32api.mouse_event(up, 0, 0, 0, 0)


def mouse_down(x, y):
    aim(x, y)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)


def mouse_move(x, y):
    """Real mouse-move input (absolute, over every monitor), so drags work in every app."""
    l, t, sw, sh = desktop()
    win32api.mouse_event(win32con.MOUSEEVENTF_MOVE | win32con.MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
                         ((int(x) - l) * 65536 + sw - 1) // sw, ((int(y) - t) * 65536 + sh - 1) // sh, 0, 0)


def mouse_up():
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


def left_button_held():
    return bool(win32api.GetAsyncKeyState(win32con.VK_LBUTTON) & 0x8000)


def scroll(amount):
    """Mouse wheel on the window under the cursor. amount > 0 scrolls up (120 = one notch)."""
    win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, int(amount), 0)


def back_forward(forward):
    """Mouse side button (back / forward) on the window under the cursor: browsers, File Explorer..."""
    button = XBUTTON2 if forward else XBUTTON1
    win32api.mouse_event(MOUSEEVENTF_XDOWN, 0, 0, button, 0)
    win32api.mouse_event(MOUSEEVENTF_XUP, 0, 0, button, 0)


def media_key(name):
    """Press a keyboard media key (volume_up/down, play_pause, next, previous): works in any app."""
    vk = VK[name]
    win32api.keybd_event(vk, 0, win32con.KEYEVENTF_EXTENDEDKEY, 0)
    win32api.keybd_event(vk, 0, win32con.KEYEVENTF_EXTENDEDKEY | win32con.KEYEVENTF_KEYUP, 0)


# ---- windows ---------------------------------------------------------------------
def window_at(x, y, own):
    hwnd = win32gui.WindowFromPoint((x, y))
    if not hwnd:
        return None
    hwnd = win32gui.GetAncestor(hwnd, win32con.GA_ROOT)
    if not hwnd or hwnd == own or win32gui.GetClassName(hwnd) in IGNORED_CLASSES:
        return None
    return hwnd


def title_of(hwnd):
    try:
        return win32gui.GetWindowText(hwnd)[:40] or "(untitled)"
    except Exception:
        return "?"


def minimize(hwnd):
    win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)


def maximize(hwnd):
    win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)


def restore_if_maximized(hwnd):
    if win32gui.GetWindowPlacement(hwnd)[1] == win32con.SW_SHOWMAXIMIZED:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)


def get_rect(hwnd):
    return win32gui.GetWindowRect(hwnd)     # (l, t, r, b)


def set_rect(hwnd, x, y, w, h):
    win32gui.SetWindowPos(hwnd, None, int(x), int(y), int(w), int(h),
                          win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE)


def work_area(hwnd):
    mon = win32api.MonitorFromWindow(hwnd, win32con.MONITOR_DEFAULTTONEAREST)
    return win32api.GetMonitorInfo(mon)["Work"]  # (l, t, r, b) without the taskbar
