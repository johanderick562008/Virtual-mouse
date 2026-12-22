"""Linux (X11 / Xorg desktops): mouse, keys and window control for Virtual Mouse.

Uses python-xlib only (plain Python, nothing to compile): the XTEST extension for mouse and keys, and the
standard EWMH window-manager messages for minimize / maximize / move / resize, which GNOME, KDE, Xfce,
Cinnamon, MATE and most other desktops understand.

Wayland sessions don't let apps move the mouse or other windows, so there it asks you to log in with
the "Xorg" session instead (one click on the login screen).
"""
import fcntl
import os
import shutil
import subprocess
import tempfile
import time

import cv2
from Xlib import X, display
from Xlib.ext import xtest
from Xlib.protocol import event

NAME = "Linux"
OWN_TITLE_PREFIX = "Virtual Mouse ("
_IGNORED_TYPES = {"_NET_WM_WINDOW_TYPE_DESKTOP", "_NET_WM_WINDOW_TYPE_DOCK"}
# media keys (X keysyms)
_KEYSYMS = {"volume_down": 0x1008FF11, "volume_up": 0x1008FF13, "play_pause": 0x1008FF14,
            "previous": 0x1008FF16, "next": 0x1008FF17}
_FALLBACK = {"volume_up": [["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+2%"]],
             "volume_down": [["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-2%"]],
             "play_pause": [["playerctl", "play-pause"]], "next": [["playerctl", "next"]],
             "previous": [["playerctl", "previous"]]}

WAYLAND_MESSAGE = (
    "Your desktop is running Wayland, which doesn't allow apps to move the mouse or other windows.\n\n"
    "Log out, click your name, then click the gear icon (bottom right) and choose \"Ubuntu on Xorg\" "
    "(or \"GNOME on Xorg\" / \"Plasma (X11)\"), log in, and open Virtual Mouse again.")

_d = None
_held = False
_scroll_acc = 0.0


def _disp():
    global _d
    if _d is None:
        _d = display.Display()
    return _d


def _root():
    return _disp().screen().root


def _atom(name):
    return _disp().intern_atom(name)


def _prop(win, name):
    try:
        p = win.get_full_property(_atom(name), X.AnyPropertyType)
        return p.value if p is not None else None
    except Exception:
        return None


def _sync():
    _disp().sync()


# ---- app setup ----------------------------------------------------------------
def app_init():
    pass


def setup():
    if os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland":
        return WAYLAND_MESSAGE
    if not os.environ.get("DISPLAY"):
        return "No graphical desktop (X11 display) found. Start Virtual Mouse from your desktop session."
    try:
        d = _disp()
    except Exception as e:
        return f"Could not connect to the desktop (X11): {e}"
    if not d.has_extension("XTEST"):
        return "Your X server has no XTEST extension, which Virtual Mouse needs to move the mouse."
    return None


def camera_backends():
    return [cv2.CAP_V4L2]


def double_click_time():
    return 0.4      # GTK / Qt default


def message_box(text, error=False):
    for tool in (["zenity", "--error" if error else "--info", "--title=Virtual Mouse", f"--text={text}"],
                 ["kdialog", "--title", "Virtual Mouse", "--error" if error else "--msgbox", text]):
        if shutil.which(tool[0]):
            subprocess.run(tool)
            return
    print(text)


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
    return os.getpid()          # our camera window is skipped by process id (and title)


def set_window_icon(own, icon_path):
    pass                        # the .desktop launcher sets the icon


# ---- mouse and keys -------------------------------------------------------------
def desktop():
    s = _disp().screen()        # one X screen spans every monitor
    return 0, 0, s.width_in_pixels, s.height_in_pixels


def set_cursor(x, y):
    xtest.fake_input(_disp(), X.MotionNotify, x=int(x), y=int(y))
    _sync()


def _button(b, down):
    xtest.fake_input(_disp(), X.ButtonPress if down else X.ButtonRelease, b)
    _sync()


def click(x, y, button="left", double=False):
    set_cursor(x, y)
    b = 3 if button == "right" else 1
    for n in range(2 if double else 1):
        if n:
            time.sleep(0.05)
        _button(b, True)
        _button(b, False)


def mouse_down(x, y):
    global _held
    set_cursor(x, y)
    _button(1, True)
    _held = True


def mouse_move(x, y):
    set_cursor(x, y)


def mouse_up():
    global _held
    _button(1, False)
    _held = False


def left_button_held():
    return _held


def scroll(amount):
    """amount > 0 scrolls up; 120 = one wheel notch (X sends whole notches: buttons 4 / 5)."""
    global _scroll_acc
    _scroll_acc += amount
    while abs(_scroll_acc) >= 120:
        up = _scroll_acc > 0
        _button(4 if up else 5, True)
        _button(4 if up else 5, False)
        _scroll_acc -= 120 if up else -120


def back_forward(forward):
    """Mouse side buttons 8 / 9 (back / forward) on the window under the cursor: browsers, file managers."""
    b = 9 if forward else 8
    _button(b, True)
    _button(b, False)


def media_key(name):
    code = _disp().keysym_to_keycode(_KEYSYMS[name])
    if code:
        xtest.fake_input(_disp(), X.KeyPress, code)
        xtest.fake_input(_disp(), X.KeyRelease, code)
        _sync()
        return
    for cmd in _FALLBACK[name]:          # no media key on this keyboard layout: ask PulseAudio / the player
        if shutil.which(cmd[0]):
            subprocess.run(cmd, capture_output=True, timeout=2)


# ---- windows ---------------------------------------------------------------------
def _send(win, name, data):
    data = (list(data) + [0] * 5)[:5]
    ev = event.ClientMessage(window=win, client_type=_atom(name), data=(32, data))
    _root().send_event(ev, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
    _disp().flush()


def _extents(win):
    e = _prop(win, "_NET_FRAME_EXTENTS")     # left, right, top, bottom of the title bar / border
    return tuple(e[:4]) if e is not None and len(e) >= 4 else (0, 0, 0, 0)


def _title(win):
    for name in ("_NET_WM_NAME", "WM_NAME"):
        v = _prop(win, name)
        if v:
            return v.decode("utf-8", "replace") if isinstance(v, bytes) else str(v)
    return ""


def window_at(x, y, own):
    ids = _prop(_root(), "_NET_CLIENT_LIST_STACKING") or _prop(_root(), "_NET_CLIENT_LIST") or []
    hidden = _atom("_NET_WM_STATE_HIDDEN")
    for wid in reversed(list(ids)):                  # topmost first
        win = _disp().create_resource_object("window", wid)
        try:
            if win.get_attributes().map_state != X.IsViewable:
                continue
            if hidden in (_prop(win, "_NET_WM_STATE") or []):
                continue
            l, t, r, b = get_rect(win)
            if not (l <= x < r and t <= y < b):
                continue
            types = _prop(win, "_NET_WM_WINDOW_TYPE") or []
            if any(_disp().get_atom_name(a) in _IGNORED_TYPES for a in types):
                return None                          # desktop or panel
            pid = _prop(win, "_NET_WM_PID")
            if (own and pid is not None and len(pid) and pid[0] == own) or _title(win).startswith(OWN_TITLE_PREFIX):
                return None                          # our own camera window
            return win
        except Exception:
            continue
    return None


def title_of(win):
    try:
        return _title(win)[:40] or "(untitled)"
    except Exception:
        return "?"


def minimize(win):
    _send(win, "WM_CHANGE_STATE", [3])               # IconicState
    _sync()


def _set_maximized(win, on):
    _send(win, "_NET_WM_STATE", [1 if on else 0, _atom("_NET_WM_STATE_MAXIMIZED_VERT"),
                                 _atom("_NET_WM_STATE_MAXIMIZED_HORZ"), 1])
    _sync()


def maximize(win):
    _set_maximized(win, True)


def restore_if_maximized(win):
    state = _prop(win, "_NET_WM_STATE") or []
    if _atom("_NET_WM_STATE_MAXIMIZED_VERT") in state or _atom("_NET_WM_STATE_MAXIMIZED_HORZ") in state:
        _set_maximized(win, False)
        time.sleep(0.05)                             # let the window manager restore it first


def get_rect(win):
    """Outer rect (with the title bar) in screen pixels: (l, t, r, b)."""
    g = win.get_geometry()
    p = _root().translate_coords(win, 0, 0)          # window's (0, 0) on the screen
    el, er, et, eb = _extents(win)
    return p.x - el, p.y - et, p.x + g.width + er, p.y + g.height + eb


def set_rect(win, x, y, w, h):
    el, er, et, eb = _extents(win)
    cw, ch = max(int(w) - el - er, 1), max(int(h) - et - eb, 1)
    # _NET_MOVERESIZE_WINDOW: NorthWest gravity (x, y = outer top-left), x/y/width/height given, from a pager
    _send(win, "_NET_MOVERESIZE_WINDOW", [1 | (0xF << 8) | (2 << 12), int(x), int(y), cw, ch])
    _sync()


def work_area(win):
    """Screen area without panels / docks, on the monitor the window is on: (l, t, r, b)."""
    s = _disp().screen()
    area = (0, 0, s.width_in_pixels, s.height_in_pixels)
    wa = _prop(_root(), "_NET_WORKAREA")
    cur = (_prop(_root(), "_NET_CURRENT_DESKTOP") or [0])[0]
    if wa is not None and len(wa) >= 4 * (cur + 1):
        x, y, w, h = wa[4 * cur:4 * cur + 4]
        area = (x, y, x + w, y + h)
    try:
        l, t, r, b = get_rect(win)
        cx, cy = (l + r) / 2, (t + b) / 2
        for m in _root().xrandr_get_monitors().monitors:
            if m.x <= cx < m.x + m.width_in_pixels and m.y <= cy < m.y + m.height_in_pixels:
                return (max(area[0], m.x), max(area[1], m.y),
                        min(area[2], m.x + m.width_in_pixels), min(area[3], m.y + m.height_in_pixels))
    except Exception:
        pass
    return area
