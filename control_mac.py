"""Mac: mouse, keys and window control for Virtual Mouse.

Uses Apple's own interfaces through pyobjc: Quartz events for the mouse and keys, and the Accessibility
API to minimize, maximize, move and resize other apps' windows. macOS asks once for permission:
System Settings > Privacy & Security > Accessibility > turn on Terminal.
"""
import fcntl
import os
import subprocess
import tempfile
import time

import AppKit
import ApplicationServices as AX
import cv2
import Quartz

NAME = "Mac"
_PT = getattr(AX, "kAXValueTypeCGPoint", None) or AX.kAXValueCGPointType
_SZ = getattr(AX, "kAXValueTypeCGSize", None) or AX.kAXValueCGSizeType
_NX_KEYS = {"volume_up": 0, "volume_down": 1, "play_pause": 16, "next": 17, "previous": 18}
_KEY_LEFT_BRACKET, _KEY_RIGHT_BRACKET = 33, 30      # Cmd+[ = back, Cmd+] = forward

PERMISSION_MESSAGE = (
    "Virtual Mouse needs your permission to move the mouse and windows.\n\n"
    "Open System Settings > Privacy & Security > Accessibility, turn on Terminal "
    "(macOS may have opened this for you), then open Virtual Mouse again.")

_held = False
_last_click = (0.0, (0, 0), None, 0)     # time, place, button, click count (for double clicks)


# ---- app setup ----------------------------------------------------------------
def app_init():
    pass


def setup():
    trusted = AX.AXIsProcessTrustedWithOptions({AX.kAXTrustedCheckOptionPrompt: True})  # asks once
    return None if trusted else PERMISSION_MESSAGE


def camera_backends():
    return [cv2.CAP_AVFOUNDATION]


def double_click_time():
    try:
        return float(AppKit.NSEvent.doubleClickInterval())
    except Exception:
        return 0.5


def message_box(text, error=False):
    t = text.replace("\\", "\\\\").replace('"', '\\"')
    icon = "stop" if error else "note"
    subprocess.run(["osascript", "-e", f'display dialog "{t}" with title "Virtual Mouse" '
                                       f'buttons {{"OK"}} default button 1 with icon {icon}'], capture_output=True)


_LOCK = None


def single_instance():
    global _LOCK
    _LOCK = open(os.path.join(tempfile.gettempdir(), f"virtual-mouse-{os.getuid()}.lock"), "w")
    try:
        fcntl.flock(_LOCK, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def take_over(title):
    """Another copy is already open: wait a moment in case it is closing. True = start here."""
    for _ in range(20):
        time.sleep(0.25)
        if single_instance():
            return True
    message_box("Virtual Mouse is already running.\n\nLook for its camera window (press Q in it to quit).")
    return False


def find_own_window(title):
    return os.getpid()          # our camera window is skipped by process id


def set_window_icon(own, icon_path):
    pass


# ---- mouse and keys -------------------------------------------------------------
def desktop():
    """(left, top, width, height) of all displays together (points, top-left origin)."""
    err, ids, n = Quartz.CGGetActiveDisplayList(32, None, None)
    rects = [Quartz.CGDisplayBounds(i) for i in list(ids or [])[:n]] or \
        [Quartz.CGDisplayBounds(Quartz.CGMainDisplayID())]
    l = min(r.origin.x for r in rects)
    t = min(r.origin.y for r in rects)
    r_ = max(r.origin.x + r.size.width for r in rects)
    b = max(r.origin.y + r.size.height for r in rects)
    return int(l), int(t), int(r_ - l), int(b - t)


def _post(ev):
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)


def _mouse(kind, x, y, button=Quartz.kCGMouseButtonLeft, clicks=1):
    ev = Quartz.CGEventCreateMouseEvent(None, kind, (float(x), float(y)), button)
    Quartz.CGEventSetIntegerValueField(ev, Quartz.kCGMouseEventClickState, clicks)
    _post(ev)


def _cursor_pos():
    p = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
    return p.x, p.y


def _click_count(x, y, button):
    """macOS apps only see a double click if the event says so: count clicks close in time and place."""
    global _last_click
    t = time.time()
    lt, lp, lb, ln = _last_click
    n = ln + 1 if (lb == button and t - lt < double_click_time()
                   and abs(x - lp[0]) <= 5 and abs(y - lp[1]) <= 5) else 1
    _last_click = (t, (x, y), button, n)
    return n


def set_cursor(x, y):
    _mouse(Quartz.kCGEventLeftMouseDragged if _held else Quartz.kCGEventMouseMoved, x, y)


def click(x, y, button="left", double=False):
    if button == "right":
        down, up, b = Quartz.kCGEventRightMouseDown, Quartz.kCGEventRightMouseUp, Quartz.kCGMouseButtonRight
    else:
        down, up, b = Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp, Quartz.kCGMouseButtonLeft
    _mouse(Quartz.kCGEventMouseMoved, x, y)
    for i in range(2 if double else 1):
        if i:
            time.sleep(0.05)
        n = _click_count(x, y, button)
        _mouse(down, x, y, b, n)
        _mouse(up, x, y, b, n)


def mouse_down(x, y):
    global _held
    _mouse(Quartz.kCGEventMouseMoved, x, y)
    _mouse(Quartz.kCGEventLeftMouseDown, x, y, clicks=_click_count(x, y, "left"))
    _held = True


def mouse_move(x, y):
    _mouse(Quartz.kCGEventLeftMouseDragged, x, y)


def mouse_up():
    global _held
    x, y = _cursor_pos()
    _mouse(Quartz.kCGEventLeftMouseUp, x, y, clicks=max(_last_click[3], 1))
    _held = False


def left_button_held():
    return _held


def scroll(amount):
    """amount > 0 scrolls up (120 = one Windows wheel notch = 40 pixels here)."""
    _post(Quartz.CGEventCreateScrollWheelEvent(None, Quartz.kCGScrollEventUnitPixel, 1, int(amount / 3)))


def _key(code, flags=0):
    for down in (True, False):
        ev = Quartz.CGEventCreateKeyboardEvent(None, code, down)
        if flags:
            Quartz.CGEventSetFlags(ev, flags)
        _post(ev)


def back_forward(forward):
    """Cmd+[ / Cmd+] : back / forward in Safari, Chrome, Firefox, Finder... (goes to the active app)."""
    _key(_KEY_RIGHT_BRACKET if forward else _KEY_LEFT_BRACKET, Quartz.kCGEventFlagMaskCommand)


def media_key(name):
    """Keyboard media keys (volume, play / pause, next, previous): work with any player."""
    key = _NX_KEYS[name]
    for down in (True, False):
        flags = 0xA00 if down else 0xB00
        data1 = (key << 16) | ((0xA if down else 0xB) << 8)
        ev = AppKit.NSEvent.otherEventWithType_location_modifierFlags_timestamp_windowNumber_context_subtype_data1_data2_(
            14, (0, 0), flags, 0, 0, None, 8, data1, -1)     # 14 = NSEventTypeSystemDefined, 8 = media key
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev.CGEvent())


# ---- windows ---------------------------------------------------------------------
class Win:
    """Another app's window: its Accessibility element, process id and app name."""

    def __init__(self, ax, pid, owner):
        self.ax, self.pid, self.owner = ax, pid, owner


def _get(el, attr):
    err, v = AX.AXUIElementCopyAttributeValue(el, attr, None)
    return v if err == 0 else None


def _value(v, kind):
    ok, s = AX.AXValueGetValue(v, kind, None)
    return s if ok else None


def _match(pid, bounds):
    """The app's Accessibility window that matches the on-screen window bounds best."""
    X0, Y0, W0, H0 = bounds
    best, best_d = None, 1e9
    for w in _get(AX.AXUIElementCreateApplication(pid), "AXWindows") or []:
        p, s = _get(w, "AXPosition"), _get(w, "AXSize")
        p, s = (_value(p, _PT) if p else None), (_value(s, _SZ) if s else None)
        if p is None or s is None:
            continue
        d = abs(p.x - X0) + abs(p.y - Y0) + abs(s.width - W0) + abs(s.height - H0)
        if d < best_d:
            best, best_d = w, d
    return best


def window_at(x, y, own):
    opts = Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements
    for w in Quartz.CGWindowListCopyWindowInfo(opts, Quartz.kCGNullWindowID) or []:   # front to back
        if w.get(Quartz.kCGWindowLayer, 1) != 0:          # menu bar, Dock, overlays
            continue
        b = w.get(Quartz.kCGWindowBounds)
        X0, Y0, W0, H0 = b["X"], b["Y"], b["Width"], b["Height"]
        if not (X0 <= x < X0 + W0 and Y0 <= y < Y0 + H0):
            continue
        pid = int(w.get(Quartz.kCGWindowOwnerPID, 0))
        if pid == own:
            return None                                    # our own camera window
        ax = _match(pid, (X0, Y0, W0, H0))
        return Win(ax, pid, str(w.get(Quartz.kCGWindowOwnerName, ""))) if ax is not None else None
    return None


def title_of(win):
    try:
        t = _get(win.ax, "AXTitle") or ""
        return (f"{win.owner}: {t}" if t else win.owner)[:40] or "(untitled)"
    except Exception:
        return "?"


def minimize(win):
    AX.AXUIElementSetAttributeValue(win.ax, "AXMinimized", True)


def maximize(win):
    l, t, r, b = work_area(win)          # fill the screen except the menu bar and Dock
    set_rect(win, l, t, r - l, b - t)


def restore_if_maximized(win):
    if _get(win.ax, "AXFullScreen"):     # leave the green-button full screen first
        AX.AXUIElementSetAttributeValue(win.ax, "AXFullScreen", False)
        time.sleep(0.8)                  # the animation


def get_rect(win):
    p = _value(_get(win.ax, "AXPosition"), _PT)
    s = _value(_get(win.ax, "AXSize"), _SZ)
    return int(p.x), int(p.y), int(p.x + s.width), int(p.y + s.height)


def set_rect(win, x, y, w, h):
    pos = AX.AXValueCreate(_PT, Quartz.CGPointMake(float(x), float(y)))
    size = AX.AXValueCreate(_SZ, Quartz.CGSizeMake(float(w), float(h)))
    AX.AXUIElementSetAttributeValue(win.ax, "AXPosition", pos)
    AX.AXUIElementSetAttributeValue(win.ax, "AXSize", size)
    AX.AXUIElementSetAttributeValue(win.ax, "AXPosition", pos)   # again: some apps clamp size first


def work_area(win):
    """Screen area without the menu bar and Dock, on the screen the window is on: (l, t, r, b)."""
    screens = list(AppKit.NSScreen.screens())
    main_h = screens[0].frame().size.height      # Cocoa counts y up from the main screen's bottom

    def top_left(f):
        top = main_h - (f.origin.y + f.size.height)
        return int(f.origin.x), int(top), int(f.origin.x + f.size.width), int(top + f.size.height)
    try:
        l, t, r, b = get_rect(win)
        cx, cy = (l + r) / 2, (t + b) / 2
    except Exception:
        cx = cy = None
    for s in screens:
        fl, ft, fr, fb = top_left(s.frame())
        if cx is not None and fl <= cx < fr and ft <= cy < fb:
            return top_left(s.visibleFrame())
    return top_left(screens[0].visibleFrame())
