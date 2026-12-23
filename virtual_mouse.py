"""
Virtual Mouse - control Windows with hand gestures through the webcam (Vision Pro style).

Gestures (palm facing the camera):
  Open hand or point (index up) -> move the cursor (follows the centre of your palm)
  Pinch thumb + index, quick    -> left click (pinch twice quickly = double click)
  Pinch and hold (or pinch+move)-> hold the left button down: drag windows by the title bar,
                                   files, text, sliders... open your fingers to let go
  Three fingers up (ring too)   -> double click
  Index + pinky up (rock sign)  -> right click
  BOTH hands pinch on a window  -> resize it: pull apart = bigger, push together = smaller
                                   squeeze small + release = minimize, stretch to full + release = maximize
  Thumbs up                     -> scroll up (hold: speeds up)
  Peace sign (index + middle)   -> scroll down (hold: speeds up)
  Peace sign, quick swipe L / R -> back / forward (browser, File Explorer...)
  Thumb + index + pinky out     -> media: move up / down = volume, left / right = previous / next track,
                                   hold still and let go = play / pause
  Thumb + pinky out (call-me)   -> maximize the window under the cursor (palm or back of hand)
  Fist (close all 5 fingers), hold ~0.4 s -> minimize the window under the cursor
  Open palm, quick swipe up     -> maximize window

  Pinch and gestures act where you pointed just before your fingers moved.
  Three fingers, rock sign and call-me act once: show another gesture (or lower your hand) to repeat.

Keys (click the preview window first):  P = pause / resume    C = next camera (e.g. your phone)
                                        H = fit the pinch to your hand (20 s)    Q or Esc = quit

Run:  python virtual_mouse.py              normal
      python virtual_mouse.py --selftest   check camera + model speed, controls nothing
      python virtual_mouse.py --camera 1   use another camera
"""

import argparse
import ctypes
import math
import os
import sys
import threading
import time
from collections import deque

import cv2
import numpy as np
import mediapipe as mp
import win32api
import win32con
import win32gui
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python import vision

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(HERE, "hand_landmarker.task")
PREVIEW_TITLE = "Virtual Mouse (P pause, C camera, Q quit)"
CAMERA_FILE = os.path.join(HERE, "camera.txt")     # remembers the camera you chose with the C key
HAND_FILE = os.path.join(HERE, "hand.json")        # pinch settings fitted to your hand (H key): two numbers

# ---- tuning ---------------------------------------------------------------
CAM_W, CAM_H, CAM_FPS = 640, 480, 30
BOX_X = (0.20, 0.80)        # part of the camera image (palm centre) mapped to the screen width
BOX_Y = (0.27, 0.60)        # ... and to the screen height. From your recording: reaching up, your palm gets
                            # to ~0.22; below ~0.65 your hand starts leaving the camera view
FILTER_MIN_CUTOFF = 1.0     # lower = steadier cursor when your hand is still
FILTER_BETA = 0.02          # higher = less lag when you move fast
# Pinch: thumb-index gap / hand size as SEEN IN THE PICTURE (2D). The model's 3D depth is a guess: your
# touching fingers measured anywhere from 0.05 to 0.70 in 3D, but 0.03-0.20 in the picture.
PINCH_ON = 0.25             # gap below this = fingers touch ...
PINCH_DROP = 0.06           # ... and at least this much below the widest gap since the last pinch
PINCH_OPEN_RISE = 0.10      # open again = gap this much above the tightest point of the pinch ...
PINCH_OPEN_MIN = 0.26       # ... and above this
PINCH_WIDE = 0.45           # above this the fingers are clearly apart
PINCH_GAP_3D_MAX = 0.80     # fingers merely lined up with the camera (not touching) are further apart in 3D
PINCH_REACH = 0.46          # index tip-to-knuckle / hand size: smaller = index curled into a fist, not a pinch
PINCH_INDEX_MIN = 0.90      # index tip-to-wrist / middle-joint-to-wrist: smaller = index curling
PINCH_INDEX_ANGLE = 92      # index bend (degrees) must be more open than this for a pinch
PINCH_STAY_REACH = 0.36     # once pinching, your index may curl a bit more than that while you drag
PINCH_STAY_ANGLE = 75
PINCH_FIRM_S = 0.35         # a pinch held longer than this, or moved (DRAG_START), is a hold / drag: it only ends
PINCH_FIRM_FRAMES = 3       # when the fingers stay clearly apart for this many frames, or slightly apart for
PINCH_FIRM_SOFT = 5         # this many. A quick pinch ends at the first open frame, so clicks are instant
PINCH_BLUR_STEP = 0.03      # palm moving more than this (fraction of the image) per frame = blurred picture: an
PINCH_BLUR_WEIGHT = 0.4     # open frame then counts only this much, so moving fast never drops your window
PINCH_WARY_FRAMES = 3       # coming out of another gesture (fist, thumbs up, peace sign...) or right after your
                            # hand appears, the fingers brush past each other: then the touch must last this
                            # many frames. From an open, pointing or relaxed hand a pinch counts at once
PINCH_FIST_THUMB = 0.66     # all other fingers folded and thumb tip to pinky knuckle below this = a fist
THUMB_AWAY = 0.50           # 3D thumb-index gap that counts as the thumb being away (thumbs up / down)
EXT_STRAIGHT = 1.15         # finger tip-to-wrist / middle-joint-to-wrist: above = straight (yours: ~1.37)
EXT_FOLDED = 0.88           # ... below = folded (yours: ~0.65); in between = half up (your ring in
                            # "three fingers" measured ~0.99)
EXT_MARGIN = 0.03           # a finger must pass a limit by this much to change state (no flicker)
POSE_HOLD_S = 0.10          # a pose must last this long to count
CLICK_HOLD_S = 0.15         # click poses must last this long
MAXIMIZE_HOLD_S = 0.30      # pinky-up must last this long to maximize
FIST_HOLD_S = 0.4           # close all fingers this long to minimize
FIST_THUMB_MAX = 0.85       # thumb tip to pinky knuckle / hand size: your fist 0.61-0.72, thumbs 1.2+
FIST_INDEX_REACH = 0.55     # index tip to knuckle / hand size: your fist 0.26-0.51, pinch while dragging 0.5+
FIST_AFTER_THUMB_S = 0.6    # no fist-minimize right after a pinch or thumbs up/down (hand passes through a fist)
PINKY_THUMB_MIN = 0.75      # maximize sign: thumb tip to pinky knuckle / hand size (yours 0.75-1.5)
THUMB_DIR_MIN = 0.55       # how vertical the thumb must point for thumbs up / down (1 = straight)
DRAG_START = 0.07           # a held pinch must move the palm this far (fraction of the camera image) to
                            # drag; less = a click in place. Your pinches drift up to ~0.04, drags move 0.16+
DRAG_CATCHUP_S = 0.25       # after a drag starts, the window catches up with your hand over this time
TAP_MAX_S = 0.45            # pinch shorter than this = click; longer = press and hold
TWO_HAND_AFTER_S = 0.20     # look for a second hand (resize) only once a pinch lasts this long: quick
                            # pinches keep the fast one-hand detector
DRAG_MOVE_MIN_S = 0.15      # a pinch must last this long before moving it can drag (quick taps never drag)
DOUBLE_TAP_PX = 90          # two pinch clicks within Windows' double-click time and this close on screen
                            # land on the same pixel, so Windows sees a real double click (your hand drifted
                            # 61-73 px between quick double pinches; separate clicks were 400+ px apart)
SWIPE_WINDOW_S = 0.30
SWIPE_MIN_DIST = 0.20       # fraction of the camera image a swipe must travel
SWIPE_COOLDOWN_S = 1.0
SWIPE_MAX_STEP = 0.15       # a jump bigger than this between two frames is tracking losing and re-finding
                            # the hand, not a swipe
RESIZE_MIN_SCALE = 0.25     # smallest the window can be squeezed while resizing
MINIMIZE_SCALE = 0.45       # squeeze below this (vs start size) and release -> minimize
MIN_W, MIN_H = 320, 200     # never resize a window smaller than this (pixels)
LOST_GRACE_S = 0.30         # keep state through brief tracking dropouts
HELD_GRACE_S = 0.50         # ... longer while holding / dragging: fast moves blur the hand away for a moment
MAX_CAMERAS = 5             # camera numbers 0-4 are tried when you press C
PHONE_WAIT_S = 60           # a phone used as a camera first asks you to allow it: wait this long
CAMERA_LOST_S = 3.0         # no picture for this long (laptop slept, another app took the camera): reconnect
DEADZONE_PX = 2.0           # ignore cursor shimmer smaller than this
SETTLE_S = 0.12             # when a gesture starts, act where the cursor was this long before
THUMB_OUT_ON = 0.85         # thumb tip to pinky knuckle / hand size: thumb counts as sticking out
THUMB_OUT_OFF = 0.70        # ... and stops counting below this
SCROLL_SPEED = 400          # wheel units per second when thumbs up/down starts (120 = one notch)
SCROLL_MAX = 1800           # ... speeding up to this
SCROLL_RAMP_S = 1.5         # ... over this many seconds
MEDIA_THUMB_MIN = 1.00      # media sign (thumb + index + pinky out): thumb tip to pinky knuckle / hand size.
                            # Your rock sign (right click) keeps the thumb in: 0.49-0.83
MEDIA_HOLD_S = 0.30         # hold the media sign still this long, then let go = play / pause
MEDIA_DEADZONE = 0.06       # hand must move this far (fraction of the camera image) before volume changes ...
MEDIA_VOL_STEP = 0.035      # ... then one volume step (2%) per this much movement up / down
MEDIA_TRACK_DIST = 0.15     # move this far left / right with the media sign = previous / next track

# landmark indices
WRIST, THUMB_MCP, THUMB_IP, THUMB_TIP, INDEX_MCP, INDEX_TIP, MIDDLE_MCP, PINKY_MCP = 0, 2, 3, 4, 5, 8, 9, 17
FINGERS = {"index": (5, 6, 8), "middle": (9, 10, 12), "ring": (13, 14, 16), "pinky": (17, 18, 20)}
PALM = (0, 5, 9, 13, 17)
CONNECTIONS = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10),
               (10, 11), (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18),
               (18, 19), (19, 20), (0, 17)]

CURSOR_POSES = {"open", "point", "pinch"}
CLICK_POSES = {"three": ("left", True, "Double click"),
               "rock": ("right", False, "Right click")}
LABELS = {"open": "OPEN", "point": "POINT", "pinch": "PINCH", "peace": "SCROLL DOWN",
          "three": "DOUBLE CLICK", "rock": "RIGHT CLICK", "fist": "FIST", "other": "...",
          "thumb_up": "SCROLL UP", "thumb_down": "...", "pinky": "MAXIMIZE", "media": "MEDIA"}
SCROLL_POSES = {"thumb_up": 1, "peace": -1}   # thumbs up = scroll up, peace sign = scroll down
# thumbs down is still recognised (so it never counts as a fist), but does nothing
IGNORED_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


# ---- geometry & gesture reading -------------------------------------------
def d3(a, b):
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)


def joint_angle(a, b, c):
    """Angle at b (degrees) between b->a and b->c, in 3D. 180 = straight."""
    v1 = (a.x - b.x, a.y - b.y, a.z - b.z)
    v2 = (c.x - b.x, c.y - b.y, c.z - b.z)
    n = math.sqrt(sum(v * v for v in v1)) * math.sqrt(sum(v * v for v in v2))
    if n < 1e-9:
        return 180.0
    cos = max(-1.0, min(1.0, sum(p * q for p, q in zip(v1, v2)) / n))
    return math.degrees(math.acos(cos))


def picture_gap(lm, aspect=CAM_W / CAM_H):
    """Thumb-index gap as seen in the picture / hand size. Hand size = the largest of three palm
    lengths, so a tilted or turned hand doesn't look small."""
    def d(a, b):
        return math.hypot((lm[a].x - lm[b].x) * aspect, lm[a].y - lm[b].y)
    size = max(d(WRIST, MIDDLE_MCP), d(WRIST, INDEX_MCP), d(INDEX_MCP, PINKY_MCP) * 1.35, 1e-6)
    return d(THUMB_TIP, INDEX_TIP) / size


def features(wl):
    """Hand measurements from 3D world landmarks, all scaled by hand size (so distance-proof)."""
    size = max(d3(wl[WRIST], wl[MIDDLE_MCP]), 1e-6)
    f = {}
    for name, (mcp, pip, tip) in FINGERS.items():
        # straight finger: tip much further from the wrist than the middle joint; folded: closer
        f[name] = d3(wl[tip], wl[WRIST]) / max(d3(wl[pip], wl[WRIST]), 1e-6)
    f["gap"] = d3(wl[THUMB_TIP], wl[INDEX_TIP]) / size            # thumb tip to index tip
    f["index_reach"] = d3(wl[INDEX_TIP], wl[INDEX_MCP]) / size    # small = index curled into palm
    f["index_angle"] = joint_angle(wl[INDEX_MCP], wl[6], wl[INDEX_TIP])  # ~60 in a fist, 100+ in a pinch
    f["thumb_reach"] = d3(wl[THUMB_TIP], wl[PINKY_MCP]) / size    # large = thumb sticking out
    f["thumb_straight"] = joint_angle(wl[THUMB_MCP], wl[THUMB_IP], wl[THUMB_TIP])
    vx, vy = wl[THUMB_TIP].x - wl[THUMB_MCP].x, wl[THUMB_TIP].y - wl[THUMB_MCP].y
    f["thumb_dir"] = vy / (math.hypot(vx, vy) or 1e-6)           # -1 = straight up, +1 = straight down
    return f


class HandReader:
    """Turns 3D world landmarks into a pose, with hysteresis so poses don't flicker."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.state = {f: "F" for f in FINGERS}   # S = straight, H = half up, F = folded
        self.pinching = False
        self.pinch_min, self.pinch_t, self.open_frames, self.pinch_max = 9.0, 0.0, 0, 9.0
        self.pinch_at = self.pinch_from = None
        self.pose, self.pose_n, self.last_t, self.seen_n, self.touch_n, self.wary = "none", 0, -9.0, 0, 0, True
        self.thumb_out = False

    def _pinch(self, f, gap, t, at=(0.0, 0.0)):
        """Are thumb and index touching? The one place that decides it, for clicks, holds and drags.
        gap: thumb-index gap in the picture, at: palm centre in the picture."""
        step = math.dist(at, self.pinch_at or at)              # palm movement since the last frame
        self.pinch_at = at
        if not self.pinching:
            self.pinch_max = max(self.pinch_max, gap)
            folded = all(self.state[n] == "F" for n in ("middle", "ring", "pinky"))
            if (gap < PINCH_ON and gap < self.pinch_max - PINCH_DROP and f["gap"] < PINCH_GAP_3D_MAX
                    and f["index_reach"] > PINCH_REACH and f["index"] > PINCH_INDEX_MIN
                    and f["index_angle"] > PINCH_INDEX_ANGLE
                    and not (folded and f["thumb_reach"] < PINCH_FIST_THUMB)):
                self.touch_n += 1
                if self.touch_n < (PINCH_WARY_FRAMES if self.wary else 1):
                    return False
                self.pinching, self.pinch_min, self.pinch_t, self.open_frames = True, gap, t, 0
                self.pinch_from = at
            else:
                self.touch_n = 0
            return self.pinching
        self.pinch_min = min(self.pinch_min, gap)
        if f["index_reach"] < PINCH_STAY_REACH or f["index_angle"] < PINCH_STAY_ANGLE:
            wide = is_open = True                              # the hand is closing into a fist
        else:
            wide = gap > PINCH_WIDE
            is_open = wide or (gap > PINCH_OPEN_MIN and gap > self.pinch_min + PINCH_OPEN_RISE)
        firm = t - self.pinch_t > PINCH_FIRM_S or math.dist(at, self.pinch_from) > DRAG_START
        weight = PINCH_BLUR_WEIGHT if firm and step > PINCH_BLUR_STEP else 1
        self.open_frames = self.open_frames + weight if is_open else 0
        need = (PINCH_FIRM_FRAMES if wide else PINCH_FIRM_SOFT) if firm else 1
        if self.open_frames >= need:
            self.pinching, self.pinch_max, self.touch_n = False, gap, 0
        return self.pinching

    def _finger_state(self, name, v):
        prev = self.state[name]
        new = "S" if v >= EXT_STRAIGHT else ("F" if v < EXT_FOLDED else "H")
        if new != prev:  # hysteresis: only switch when clearly past the limit
            m = EXT_MARGIN
            if (prev == "S" and v > EXT_STRAIGHT - m) or (prev == "F" and v < EXT_FOLDED + m) or \
               (prev == "H" and EXT_FOLDED - m <= v < EXT_STRAIGHT + m):
                new = prev
        self.state[name] = new
        return new

    def read(self, wl, lm=None, t=0.0, aspect=CAM_W / CAM_H):
        """Pose name for this frame. wl: 3D points, lm: the same points in the picture, t: time (s).
        Without lm (old recordings) the 3D points seen from the front stand in for the picture."""
        self.seen_n = 1 if t - self.last_t > 0.1 else self.seen_n + 1   # frames since the hand appeared
        self.last_t = t
        if self.touch_n == 0:       # judge by what the hand did before the fingers met
            self.wary = (self.seen_n <= PINCH_WARY_FRAMES and t > 0) or \
                        (self.pose_n >= PINCH_WARY_FRAMES and self.pose not in ("open", "point", "other", "pinch"))
        pose = self._read(wl, lm, t, aspect)
        self.pose_n = self.pose_n + 1 if pose == self.pose else 1
        self.pose = pose
        return pose

    def _read(self, wl, lm=None, t=0.0, aspect=CAM_W / CAM_H):
        f = features(wl)
        gap = picture_gap(lm, aspect) if lm else picture_gap(wl, 1.0)
        for name in FINGERS:
            self._finger_state(name, f[name])

        # pinch: thumb tip touching index tip, with the index NOT curled into the palm.
        # Other fingers can be straight or curled, however you naturally pinch.
        if self._pinch(f, gap, t, palm_center(lm) if lm else (0.0, 0.0)):
            self.thumb_out = False
            return "pinch"

        I, M, R, P = (self.state[n] for n in ("index", "middle", "ring", "pinky"))
        if P == "S" and I != "S" and M != "S" and R != "S" and f["thumb_reach"] > PINKY_THUMB_MIN:
            # maximize sign: thumb + pinky out, the others closed. Yours keeps them only half
            # folded (palm side) - works the same with the palm or the back of the hand to the camera
            self.thumb_out = False
            return "pinky"
        if M == R == P == "F" and I != "S":
            # closed hand (index folded or only half up): thumbs up / down, or a fist.
            # Thumbs up/down needs the thumb clearly away from the index (so a pinch never scrolls).
            away = f["gap"] > THUMB_AWAY and f["thumb_straight"] > 140
            if self.thumb_out:
                self.thumb_out = away and f["thumb_reach"] > THUMB_OUT_OFF
            else:
                self.thumb_out = away and f["thumb_reach"] > THUMB_OUT_ON
            if self.thumb_out:
                if f["thumb_dir"] < -THUMB_DIR_MIN:
                    return "thumb_up"
                if f["thumb_dir"] > THUMB_DIR_MIN:   # yours points down at an angle (~0.7-0.85)
                    return "thumb_down"
                return "other"                 # thumb out sideways: not a fist, not a thumbs gesture
            if f["thumb_reach"] < FIST_THUMB_MAX and f["index_reach"] < FIST_INDEX_REACH:
                return "fist"                  # thumb tucked, index curled in: a real fist
            return "other"                     # thumb half out (e.g. turning into thumbs down)
        self.thumb_out = False
        if I == "S" and M == "S":
            # From your recordings: open hand = ring + pinky straight (~1.39); three fingers = ring
            # straight (1.27+) with the pinky down (<= 1.04); peace sign = ring down (<= 1.02)
            if R == "S":
                return "open" if P == "S" else "three"
            if P != "S":
                return "peace"         # index + middle up, ring and pinky down: peace sign
            return "other"
        if I == "S" and M == "F" and R == "F":
            if P == "F":
                return "point"
            # index + pinky up: thumb tucked = rock sign (right click), thumb out = media sign
            return "media" if f["thumb_reach"] > MEDIA_THUMB_MIN and f["thumb_straight"] > 140 else "rock"
        return "other"     # (maximize needs the thumb out too: a pinky alone is too easy to do by accident)


# ---- fitting the pinch to your hand (first start, or the H key) ---------------
PINCH_ON_DEFAULT = PINCH_ON
SETUP_ONS = [round(0.17 + 0.02 * k, 2) for k in range(13)]   # touch limits tried: 0.17 ... 0.41
SETUP_BENDS = (1.0, 0.92, 0.85)      # how far the index may curl in a pinch: 1 = the normal limits
SETUP_SAFETY = 2                     # a limit must also work this many steps tighter and looser
SETUP_OPEN_S, SETUP_CUE_S, SETUP_CUES, SETUP_FIST_S = 3.0, 2.0, 6, 3.0
SETUP_MIN_CAUGHT = 5                 # fewer pinches than this recognised: ask to try again


def use_pinch(on=PINCH_ON_DEFAULT, bend=1.0):
    """Set every pinch limit from two numbers. The defaults give exactly the values at the top of this file."""
    globals().update(PINCH_ON=on, PINCH_OPEN_MIN=on + 0.01, PINCH_WIDE=max(0.45, on + 0.15),
                     PINCH_REACH=0.46 * bend, PINCH_INDEX_MIN=0.90 * bend, PINCH_INDEX_ANGLE=92 * bend,
                     PINCH_GAP_3D_MAX=0.80 / bend)


def load_hand():
    """Use the saved settings. False = never set up (nor skipped) on this PC."""
    import json
    try:
        with open(HAND_FILE) as f:
            saved = json.load(f)
        on, bend = float(saved["on"]), float(saved["bend"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    if not (SETUP_ONS[0] <= on <= SETUP_ONS[-1] and SETUP_BENDS[-1] <= bend <= 1.0):
        return False
    use_pinch(on, bend)
    return True


def save_hand(on, bend):
    import json
    try:
        with open(HAND_FILE, "w") as f:
            json.dump({"on": on, "bend": bend}, f)
    except OSError:
        pass            # e.g. read-only folder: it just isn't remembered


class HandSetup:
    """Watches an open hand, a few pinches on cue and a fist, then finds the pinch limits that suit
    this hand: the normal ones if they work, else the nearest that do. Keeps hand points in memory
    only, never pictures."""

    def __init__(self, before=(PINCH_ON_DEFAULT, 1.0)):
        self.before = before                    # settings to go back to if this is skipped
        self.restart()

    def restart(self):
        self.phase, self.since, self.frames, self.cues, self.missed = "wait", None, [], [], 0
        self.tried, self.result = {}, None

    def _go(self, phase, now):
        self.phase, self.since, self.missed, self.mark = phase, now, 0, len(self.frames)

    def step(self, now, hand, aspect):
        """Feed one frame: hand = (picture points, 3D points) or None. Returns the lines to show."""
        if self.phase == "fit":
            return self._fit()
        if self.phase == "again":
            return ["I couldn't see your pinches clearly", "More light helps. R = try again   S = skip"]
        if self.phase == "wait":
            if hand is None:
                self.since = None
            elif self.since is None:
                self.since = now
            elif now - self.since > 1.0:
                self._go("open", now)
            return ["Let's fit the pinch to your hand (20 s)", "Hold up an open hand      S = skip"]
        age = now - self.since
        if hand is not None:
            self.frames.append((now, hand[0], hand[1], aspect))
        else:
            self.missed += 1
        length = {"open": SETUP_OPEN_S, "pinch": SETUP_CUES * SETUP_CUE_S, "fist": SETUP_FIST_S}[self.phase]
        if age >= length:
            if self.missed > 0.25 * (self.missed + len(self.frames) - self.mark):   # hand was out of view: redo
                del self.frames[self.mark:]
                if self.phase == "pinch":
                    self.cues = []
                self._go(self.phase, now)
            elif self.phase == "fist":
                self._go("fit", now)
            else:
                self._go("pinch" if self.phase == "open" else "fist", now)
            return ["", ""]
        if self.phase == "open":
            return ["1 of 3: keep your hand open", "Move it around a little"]
        if self.phase == "fist":
            return ["3 of 3: make a fist", "... and hold it"]
        n = int(age / SETUP_CUE_S)
        if n == len(self.cues):
            self.cues.append(now)
        squeeze = age % SETUP_CUE_S < SETUP_CUE_S / 2
        return [f"2 of 3: {'PINCH' if squeeze else 'open'}   ({n + 1} of {SETUP_CUES})",
                "Tap thumb and index together" if squeeze else "Let go and wait"]

    def score(self, on, bend):
        """(pinches caught, false ones) if these limits had been used."""
        if (on, bend) not in self.tried:
            use_pinch(on, bend)
            reader, was, starts = HandReader(), False, []
            for t, lm, wl, aspect in self.frames:
                is_pinch = reader.read(wl, lm, t, aspect) == "pinch"
                if is_pinch and not was:
                    starts.append(t)
                was = is_pinch
            use_pinch(*self.before)
            hits = [sum(c - 0.3 <= t < c - 0.3 + SETUP_CUE_S for t in starts) for c in self.cues]
            caught = sum(k > 0 for k in hits)
            self.tried[on, bend] = caught, len(starts) - caught
        return self.tried[on, bend]

    def _fit(self):
        """One small piece of work per frame, so the window never freezes."""
        if self.score(PINCH_ON_DEFAULT, 1.0) == (len(self.cues), 0):
            self._finish(PINCH_ON_DEFAULT, 1.0)                 # the normal limits already suit this hand
            return ["", ""]
        for bend in SETUP_BENDS:
            for on in SETUP_ONS:
                if (on, bend) not in self.tried:
                    self.score(on, bend)
                    return ["Fitting to your hand...", ""]
        best = None
        for bend in SETUP_BENDS:
            for k, on in enumerate(SETUP_ONS):
                # must still catch pinches if they come out a little wider, and stay quiet if a little closer
                tight = SETUP_ONS[max(k - SETUP_SAFETY, 0)]
                loose = SETUP_ONS[min(k + SETUP_SAFETY, len(SETUP_ONS) - 1)]
                value = self.tried[on, bend][0] - self.tried[on, bend][1] \
                    + 0.5 * (self.tried[tight, bend][0] - self.tried[loose, bend][1])
                key = (value, -abs(on - PINCH_ON_DEFAULT) - (1 - bend))        # equal: nearest to normal
                if best is None or key > best[0]:
                    best = key, on, bend
        _, on, bend = best
        if self.tried[on, bend][0] < SETUP_MIN_CAUGHT:
            self.phase = "again"
        else:
            self._finish(on, bend)
        return ["", ""]

    def _finish(self, on, bend):
        self.phase, self.result, self.frames = "done", (on, bend), []


class OneEuro:
    """One Euro filter: smooth when still, responsive when moving."""

    def __init__(self, min_cutoff=FILTER_MIN_CUTOFF, beta=FILTER_BETA, d_cutoff=1.0):
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.x = self.dx = self.t = None

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def reset(self):
        self.x = self.dx = self.t = None

    def __call__(self, x, t):
        if self.t is None:
            self.x, self.dx, self.t = x, 0.0, t
            return x
        dt = max(t - self.t, 1e-3)
        self.t = t
        dx = (x - self.x) / dt
        a_d = self._alpha(self.d_cutoff, dt)
        self.dx = a_d * dx + (1 - a_d) * self.dx
        a = self._alpha(self.min_cutoff + self.beta * abs(self.dx), dt)
        self.x = a * x + (1 - a) * self.x
        return self.x


def palm_center(lm):
    return (sum(lm[i].x for i in PALM) / len(PALM), sum(lm[i].y for i in PALM) / len(PALM))


def pinch_point(lm):
    return ((lm[THUMB_TIP].x + lm[INDEX_TIP].x) / 2, (lm[THUMB_TIP].y + lm[INDEX_TIP].y) / 2)


def desktop():
    """(left, top, width, height) of the whole desktop: every monitor together."""
    m = win32api.GetSystemMetrics
    w, h = m(78), m(79)                     # SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN
    if w <= 0 or h <= 0:
        return 0, 0, m(0), m(1)             # main screen only
    return m(76), m(77), w, h               # SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN (negative if a monitor
                                            # is left of / above the main one)


def to_screen(nx, ny):
    """Camera position -> desktop pixel. With several monitors the box covers all of them."""
    l, t, sw, sh = desktop()
    x = (nx - BOX_X[0]) / (BOX_X[1] - BOX_X[0])
    y = (ny - BOX_Y[0]) / (BOX_Y[1] - BOX_Y[0])
    return l + min(max(x, 0.0), 1.0) * (sw - 1), t + min(max(y, 0.0), 1.0) * (sh - 1)


# ---- Windows actions --------------------------------------------------------
def window_at(x, y, own_hwnd):
    hwnd = win32gui.WindowFromPoint((x, y))
    if not hwnd:
        return None
    hwnd = win32gui.GetAncestor(hwnd, win32con.GA_ROOT)
    if not hwnd or hwnd == own_hwnd or win32gui.GetClassName(hwnd) in IGNORED_CLASSES:
        return None
    return hwnd


def restore_if_maximized(hwnd):
    if win32gui.GetWindowPlacement(hwnd)[1] == win32con.SW_SHOWMAXIMIZED:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)


def work_area(hwnd):
    mon = win32api.MonitorFromWindow(hwnd, win32con.MONITOR_DEFAULTTONEAREST)
    return win32api.GetMonitorInfo(mon)["Work"]  # (l, t, r, b) without the taskbar


def resized_rect(rect, scale, work):
    """Scale a window rect around its centre, kept inside the work area. Returns (x, y, w, h, full)."""
    l, t, r, b = rect
    wl, wt, wr, wb = work
    ww, wh = wr - wl, wb - wt
    w = int(min(max((r - l) * scale, MIN_W), ww))
    h = int(min(max((b - t) * scale, MIN_H), wh))
    x = int(min(max((l + r) / 2 - w / 2, wl), wr - w))
    y = int(min(max((t + b) / 2 - h / 2, wt), wb - h))
    return x, y, w, h, (w >= ww and h >= wh)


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


def scroll(amount):
    """Mouse wheel on the window under the cursor. amount > 0 scrolls up (120 = one notch)."""
    win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, int(amount), 0)


MOUSEEVENTF_VIRTUALDESK = 0x4000
MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP, XBUTTON1, XBUTTON2 = 0x0080, 0x0100, 1, 2
VK_VOLUME_DOWN, VK_VOLUME_UP = 0xAE, 0xAF
VK_MEDIA_NEXT, VK_MEDIA_PREV, VK_MEDIA_PLAY_PAUSE = 0xB0, 0xB1, 0xB3


def back_forward(forward):
    """Mouse side button (back / forward) on the window under the cursor: browsers, File Explorer..."""
    button = XBUTTON2 if forward else XBUTTON1
    win32api.mouse_event(MOUSEEVENTF_XDOWN, 0, 0, button, 0)
    win32api.mouse_event(MOUSEEVENTF_XUP, 0, 0, button, 0)


def media_key(vk):
    """Press a keyboard media key (volume, play / pause, next, previous): works in any app."""
    win32api.keybd_event(vk, 0, win32con.KEYEVENTF_EXTENDEDKEY, 0)
    win32api.keybd_event(vk, 0, win32con.KEYEVENTF_EXTENDEDKEY | win32con.KEYEVENTF_KEYUP, 0)


def safe(fn, *args):
    try:
        fn(*args)
    except Exception as e:  # windows can close or refuse (e.g. admin apps)
        print(f"  (skipped: {e})")


def title_of(hwnd):
    try:
        return win32gui.GetWindowText(hwnd)[:40] or "(untitled)"
    except Exception:
        return "?"


# ---- camera & model ---------------------------------------------------------
class Camera:
    """Reads frames on a background thread so we always process the newest one.

    The camera can stop at any time (laptop sleeps, another app takes it, unplugged), and its driver
    can then block for good. So only the background thread ever waits for it, never the app, and
    next() reconnects by itself."""

    def __init__(self, index):
        self.index = index
        self.frame, self.frame_id = None, 0
        self.lock = threading.Lock()
        self.running = True
        self.last_frame = self.last_try = time.time()
        self.threads = []
        cap = self._open()
        if cap is None:
            sys.exit(f"Could not open camera {index}. Try --camera 1, or close apps using the webcam.")
        self._start(cap)

    def _open(self):
        # Media Foundation gives this webcam a steady 30 fps; DirectShow only managed ~19 fps
        # (adds ~20 ms delay per frame). DirectShow is kept as a fallback.
        for backend in (cv2.CAP_MSMF, cv2.CAP_DSHOW):
            cap = cv2.VideoCapture(self.index, backend)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
                cap.set(cv2.CAP_PROP_FPS, CAM_FPS)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                return cap
            cap.release()
        return None

    def _start(self, cap=None):
        before = self.threads[-1] if self.threads else None
        self.thread = threading.Thread(target=self._loop, args=(cap, before), daemon=True)
        self.threads.append(self.thread)
        self.thread.start()

    def _loop(self, cap, before):
        me = threading.current_thread()
        if cap is None:                                  # reconnecting
            before.join(2.0)                             # let the old connection close first
            cap = self._open()
        while cap is not None and self.running and self.thread is me:
            ok, f = cap.read()
            if not ok:
                time.sleep(0.02)
            elif self.thread is me:
                with self.lock:
                    self.frame, self.frame_id = f, self.frame_id + 1
                    self.last_frame = time.time()
        if cap is not None:
            cap.release()

    def next(self, last_id, timeout=2.0):
        end = time.time() + timeout
        while time.time() < end:
            with self.lock:
                if self.frame_id != last_id and self.frame is not None:
                    return self.frame_id, self.frame.copy()
            time.sleep(0.002)
        now = time.time()
        if self.frame_id and now - max(self.last_frame, self.last_try) > CAMERA_LOST_S:
            self.last_try = now
            self.threads = [th for th in self.threads if th.is_alive()] or self.threads[-1:]
            if len(self.threads) < 4:                    # the rest are still stuck in the camera driver
                self._start()
        return last_id, None

    def stop(self):
        self.running = False
        self.thread.join(1.0)                            # it closes the camera itself; never wait for good


def saved_camera():
    try:
        with open(CAMERA_FILE) as f:
            return max(int(f.read()), 0)
    except (OSError, ValueError):
        return 0


def save_camera(index):
    try:
        with open(CAMERA_FILE, "w") as f:
            f.write(str(index))
    except OSError:
        pass            # e.g. read-only folder: the choice just isn't remembered


def open_camera(first):
    """(camera, number) of the first camera that opens, starting at `first` and going round."""
    problem = None
    for index in [first % MAX_CAMERAS] + [(first + k) % MAX_CAMERAS for k in range(1, MAX_CAMERAS)]:
        try:
            return Camera(index), index
        except SystemExit as e:
            problem = problem or e
    raise problem


def make_landmarker(num_hands):
    if not os.path.exists(MODEL_PATH):
        sys.exit(f"Model file missing: {MODEL_PATH}\nSee README.md for how to get hand_landmarker.task.")
    opts = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=num_hands,
        min_hand_detection_confidence=0.6,
        min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.6,
    )
    return vision.HandLandmarker.create_from_options(opts)


class Detector:
    def __init__(self, num_hands=1):
        self.landmarker = make_landmarker(num_hands)
        self.t0 = time.time()
        self.last_ts = -1

    def __call__(self, frame_bgr):
        ts = max(int((time.time() - self.t0) * 1000), self.last_ts + 1)
        self.last_ts = ts
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        res = self.landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts)
        return list(zip(res.hand_landmarks, res.hand_world_landmarks))


# ---- self-test --------------------------------------------------------------
def selftest(camera):
    print("Opening camera...")
    cam = Camera(camera)
    detect = Detector()
    frames, hands, fid, shape = 0, 0, 0, None
    t0 = time.time()
    while time.time() - t0 < 5:
        fid, frame = cam.next(fid)
        if frame is None:
            continue
        shape = frame.shape
        frames += 1
        if detect(cv2.flip(frame, 1)):
            hands += 1
    cam.stop()
    print(f"Processed {frames} frames in 5 s ({frames / 5:.1f} fps), frame size "
          f"{shape[1] if shape else '?'}x{shape[0] if shape else '?'}")
    print(f"Frames with a hand detected: {hands}")
    print("SELFTEST OK" if frames > 0 else "SELFTEST FAILED: no frames")


# ---- record: capture your real gestures so the thresholds can be tuned to your hand -------
RECORD_POSES = [
    ("open", "OPEN HAND - all 5 fingers spread"),
    ("point", "POINT - only the index finger up"),
    ("pinch", "PINCH - touch thumb tip to index tip, the way you naturally would"),
    ("fist", "FIST - close all 5 fingers"),
    ("three", "THREE FINGERS - index, middle, ring up"),
    ("rock", "ROCK SIGN - index + pinky up"),
    ("pinky", "MAXIMIZE SIGN - thumb + pinky out, the rest closed"),
    ("thumb_up", "THUMBS UP"),
    ("thumb_down", "THUMBS DOWN"),
]


TAP_POSES = [
    ("taps", "QUICK PINCHES - tap thumb + index together quickly, again and again (about 1 per second)"),
    ("no_pinch", "NO PINCH - move your open hand and pointing finger around, don't pinch"),
    ("taps", "QUICK PINCHES again - tap, tap, tap... while also moving your hand a little"),
]


FULL_POSES = [   # (key, text, seconds) - the full re-recording session (--record-all)
    ("taps_low", "QUICK PINCHES LOW - hand LOW, as if clicking taskbar icons. Tap, tap, tap", 15),
    ("taps_high", "QUICK PINCHES HIGH - hand HIGH, as if clicking the top of the screen", 15),
    ("slow_click", "SLOW PINCH - pinch, keep STILL about 1 second, open. Repeat", 15),
    ("drag", "PINCH AND MOVE - pinch, move your hand, open. Repeat", 15),
    ("fist", "FIST - close all 5 fingers, thumb over the fingers. Hold", 6),
    ("thumb_down", "THUMBS DOWN - hold", 6),
    ("thumb_up", "THUMBS UP - hold", 6),
    ("to_thumb_down", "OPEN HAND then THUMBS DOWN - again and again", 12),
    ("to_fist", "OPEN HAND then FIST - again and again", 12),
    ("edges", "OPEN HAND - reach as HIGH as the top of the screen, then as LOW as the taskbar", 12),
]


MAX_POSES = [   # (key, text, seconds) - maximize gesture from both sides (--record-max)
    ("callme_front", "MAXIMIZE SIGN, PALM to camera - thumb + pinky out, rest closed", 8),
    ("callme_back", "MAXIMIZE SIGN, BACK of hand to camera - thumb + pinky out", 8),
    ("callme_turn", "MAXIMIZE SIGN - slowly turn your hand front / back / sideways", 10),
    ("rock_front", "ROCK SIGN, PALM to camera - index + pinky up (right click)", 6),
    ("rock_back", "ROCK SIGN, BACK of hand to camera - index + pinky up", 6),
    ("drag_fast", "PINCH AND DRAG - pinch, move like dragging a window, open. Repeat", 12),
]


PEACE_POSES = [   # (key, text, seconds) - peace sign = scroll down (--record-peace)
    ("peace_front", "PEACE SIGN, PALM to camera - index + middle up, rest closed. Hold", 8),
    ("peace_back", "PEACE SIGN, BACK of hand to camera - hold", 6),
    ("to_peace", "OPEN HAND then PEACE SIGN - again and again", 12),
    ("point_to_peace", "POINT (index) then PEACE SIGN - again and again", 10),
    ("three", "THREE FINGERS - index + middle + ring up. Hold", 6),
    ("to_three", "OPEN HAND then THREE FINGERS - again and again", 10),
]


MEDIA_POSES = [   # (key, text, seconds) - media sign and swipes (--record-media)
    ("media_front", "MEDIA SIGN, PALM to camera - thumb + index + pinky out. Hold still", 8),
    ("media_back", "MEDIA SIGN, BACK of hand to camera - hold still", 6),
    ("media_updown", "MEDIA SIGN - move your hand slowly up and down", 10),
    ("media_side", "MEDIA SIGN - move your hand left, then right", 10),
    ("rock", "ROCK SIGN - index + pinky up, thumb IN. Hold", 6),
    ("to_media", "OPEN HAND then MEDIA SIGN - again and again", 10),
    ("peace_swipe", "PEACE SIGN - quick swipe left, pause, quick swipe right. Repeat", 12),
]


def record(camera, out_path, poses=RECORD_POSES, hold_s=3.0, skip_s=1.0, report=True):
    import json
    cam = Camera(camera)
    detect = Detector(1)
    title = "Virtual Mouse - recording your gestures (Q to stop)"
    cv2.namedWindow(title, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(title, 800, 600)
    cv2.setWindowProperty(title, cv2.WND_PROP_TOPMOST, 1)
    samples, fid, stop = [], 0, False
    t_start = time.time()
    for n, pose in enumerate(poses):
        key, text = pose[0], pose[1]
        hold = pose[2] if len(pose) > 2 else hold_s
        reader = HandReader()
        for phase, length in (("get ready", 5.0), ("hold it", hold)):
            t0 = time.time()
            print(f"{phase.upper():10} {text}", flush=True)
            while time.time() - t0 < length and not stop:
                fid, frame = cam.next(fid)
                if frame is None:
                    continue
                frame = cv2.flip(frame, 1)
                hands = detect(frame)
                fh, fw = frame.shape[:2]
                seen = "no hand seen"
                if hands:
                    lm, wl = hands[0]
                    for a, b in CONNECTIONS:
                        cv2.line(frame, (int(lm[a].x * fw), int(lm[a].y * fh)),
                                 (int(lm[b].x * fw), int(lm[b].y * fh)), (0, 255, 120), 2)
                    seen = "reads as: " + reader.read(wl, lm, time.time(), fw / fh)
                    if phase == "hold it" and time.time() - t0 > skip_s:  # skip while the hand settles
                        samples.append({"want": key, "part": n, "t": time.time() - t_start,
                                        "world": [[p.x, p.y, p.z] for p in wl],
                                        "img": [[p.x, p.y] for p in lm]})
                if phase == "hold it" and time.time() - t0 > skip_s and not hands:
                    samples.append({"want": key, "part": n, "t": time.time() - t_start, "lost": True})
                left = length - (time.time() - t0)
                color = (0, 200, 255) if phase == "get ready" else (0, 0, 255)
                cv2.rectangle(frame, (0, 0), (fw, 95), (0, 0, 0), -1)
                step = f"{n + 1}/{len(poses)}"
                cv2.putText(frame, f"{step}  NOW SHOW:", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
                cv2.putText(frame, text.split(" - ")[0], (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 3)
                if " - " in text:
                    cv2.putText(frame, text.split(" - ", 1)[1], (10, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                                (220, 220, 220), 1)
                cv2.putText(frame, f"{phase.upper()}  {left:.1f}s", (fw - 260, 60), cv2.FONT_HERSHEY_SIMPLEX,
                            0.9, color, 3)
                cv2.putText(frame, seen, (10, fh - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                cv2.imshow(title, frame)
                if (cv2.waitKey(1) & 0xFF) in (ord("q"), 27):
                    stop = True
        if stop:
            break
    cam.stop()
    cv2.destroyAllWindows()
    with open(out_path, "w") as fh_:
        json.dump(samples, fh_)
    print(f"Saved {len(samples)} hand frames to {out_path}")
    if report:
        check_samples(out_path)


def check_samples(path):
    """Replay recorded gestures through the reader and report how each is recognised."""
    import json
    from collections import Counter
    from types import SimpleNamespace
    with open(path) as fh_:
        samples = json.load(fh_)
    by_pose = {}
    for s in samples:
        if "world" in s:
            by_pose.setdefault(s["want"], []).append((
                [SimpleNamespace(x=x, y=y, z=z) for x, y, z in s["world"]],
                [SimpleNamespace(x=p[0], y=p[1]) for p in s["img"]] if "img" in s else None, s.get("t", 0.0)))
    total_ok = total = 0
    for key, _ in RECORD_POSES:
        frames = by_pose.get(key, [])
        reader = HandReader()
        got = Counter(reader.read(*frame) for frame in frames)
        ok = got.get(key, 0)
        total_ok, total = total_ok + ok, total + len(frames)
        pct = 100 * ok / len(frames) if frames else 0
        print(f"  {key:10} {ok:3}/{len(frames):3} correct ({pct:5.1f}%)   read as: {dict(got)}")
    if total:
        print(f"OVERALL {100 * total_ok / total:.1f}% of frames recognised correctly")


# ---- main loop --------------------------------------------------------------
def run(camera, fit_hand=False):
    """fit_hand: start with fitting the pinch to this hand."""
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # real pixel coordinates on scaled displays
    cam, camera = open_camera(camera)
    detect_one = Detector(1)   # fast: used most of the time
    detect_two = Detector(2)   # slower: only while pinching, to find a second hand for zoom

    cv2.namedWindow(PREVIEW_TITLE, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(PREVIEW_TITLE, 400, 300)
    cv2.setWindowProperty(PREVIEW_TITLE, cv2.WND_PROP_TOPMOST, 1)
    own_hwnd = None

    reader, reader2 = HandReader(), HandReader()
    fx, fy = OneEuro(), OneEuro()
    cursor = None                          # (x, y) ints on screen
    prev_center = None                     # palm centre of the controlling hand, to keep following it
    raw, raw_since, stable = "none", 0.0, "none"
    click_armed = True
    pinch = None                           # dict while the index pinch (mouse button) is active
    resize, pinch_was_zoom = None, False   # resize: dict while a two-hand resize is active
    gap_filter = OneEuro(min_cutoff=1.5, beta=0.02)
    last_seen, other_seen = 0.0, 0.0
    cursor_hist = deque()                  # (time, (x, y)) of recent cursor positions
    anchor = None                          # where the current gesture began (before drift)
    scroll_acc, last_frame = 0.0, time.time()
    last_click = (-9.0, (0, 0))            # time and place of the last pinch click
    try:
        double_click_s = ctypes.windll.user32.GetDoubleClickTime() / 1000.0   # Windows setting (usually 0.5 s)
    except Exception:
        double_click_s = 0.5

    def left_click(at):
        nonlocal status, last_click
        t = time.time()
        # second pinch soon after the first, near the same spot: click exactly where the first one
        # was, so Windows sees a double click (it only allows a few pixels of movement)
        if t - last_click[0] < double_click_s and math.dist(at, last_click[1]) < DOUBLE_TAP_PX:
            at = last_click[1]
        safe(click, *at, "left")
        last_click = (t, tuple(at))
        status = "Left click"
    last_thumb = 0.0                       # last time a thumbs up/down was seen

    def cursor_before(t, fallback):
        for ts, pos in reversed(cursor_hist):
            if ts <= t:
                return pos
        return cursor_hist[0][1] if cursor_hist else fallback
    fist_since, fist_done = None, False
    history = deque()
    last_swipe = 0.0
    media = None                           # dict while the media sign is held
    peace_hist, peace_swiped = deque(), False   # peace-sign swipe = back / forward
    paused = False
    setup = None                           # HandSetup while the pinch is being fitted to your hand
    started = got_frame = time.time()
    status = "Show your hand"
    fid = 0
    fps_t, fps_n, fps = time.time(), 0, 0.0

    def reset_hand():
        nonlocal cursor, prev_center, raw, stable, pinch, resize, pinch_was_zoom, fist_since
        nonlocal anchor, scroll_acc, click_armed, media, peace_swiped
        release_mouse()
        media, peace_swiped = None, False
        peace_hist.clear()
        click_armed = True                 # hand left the view: the next finger shape acts again
        reader.reset(); reader2.reset(); fx.reset(); fy.reset();
        cursor = prev_center = anchor = None
        scroll_acc = 0.0
        cursor_hist.clear()
        raw, stable = "none", "none"
        pinch, resize, pinch_was_zoom, fist_since = None, None, False, None
        history.clear()

    def release_mouse():
        # never leave the left button stuck down
        if pinch is not None and pinch["down"]:
            safe(mouse_up)
            pinch["down"] = False

    def switch_camera(index):
        nonlocal cam, camera, fid, started, got_frame, status
        reset_hand()
        cam.stop()
        old = camera
        cam, camera = open_camera(index)
        fid, started, got_frame = 0, time.time(), time.time()
        save_camera(camera)
        if setup:
            setup.restart()
        status = f"Camera {camera}" if camera != old else "No other camera found"

    def start_setup():
        nonlocal setup, paused
        reset_hand()
        setup, paused = HandSetup((PINCH_ON, PINCH_REACH / 0.46)), False
        cv2.resizeWindow(PREVIEW_TITLE, 800, 600)       # big enough to read while your hand is up

    def end_setup(result, text):
        nonlocal setup, status
        use_pinch(*result)
        save_hand(*result)
        reset_hand()
        setup, status = None, text
        cv2.resizeWindow(PREVIEW_TITLE, 400, 300)

    def keys():
        """Handle the window's keys and X button; keeps the window alive. True = quit."""
        nonlocal paused, status
        key = cv2.waitKey(1) & 0xFF
        if key == ord("c"):
            switch_camera(camera + 1)
        if key == ord("h") and not setup:
            start_setup()
        elif setup and key == ord("s"):
            end_setup(setup.before, "Skipped - press H to do it later")
        elif setup and key == ord("r"):
            setup.restart()
        if key == ord("p") and not setup:
            paused = not paused
            status = "PAUSED - press P" if paused else "Resumed"
        return key in (ord("q"), 27) or cv2.getWindowProperty(PREVIEW_TITLE, cv2.WND_PROP_VISIBLE) < 1

    print(__doc__)
    if fit_hand:
        start_setup()
    while True:
        fid, frame = cam.next(fid, 0.1)
        if frame is None:
            if time.time() - got_frame > 1.0:
                # no camera (yet, or any more): let go of everything, say so, and stay closable
                if cursor is not None:
                    reset_hand()
                view = np.zeros((CAM_H, CAM_W, 3), np.uint8)
                for text, y in ((("Camera stopped - reconnecting..." if fid else "Starting the camera..."), 220),
                                ("On a phone: tap its notification" if camera and not fid else "", 270),
                                ("C = other camera   Q = quit", 320)):
                    cv2.putText(view, text, (40, y), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
                cv2.imshow(PREVIEW_TITLE, view)
            if keys():
                break
            if fid == 0 and camera and time.time() - started > PHONE_WAIT_S:
                switch_camera(0)                 # the phone never answered: back to the webcam
            elif fid == 0 and not camera and time.time() - started > 8:
                # opened but never sent a picture: usually another app (Zoom, Teams, Camera...) has it
                cam.stop()
                sys.exit("The camera isn't sending any picture.\n\nClose other apps that use the webcam "
                         "(Zoom, Teams, Camera...), check the camera's privacy shutter, then open Virtual Mouse again.")
            continue
        frame = cv2.flip(frame, 1)
        now = got_frame = time.time()
        h, w = frame.shape[:2]
        fps_n += 1
        if now - fps_t >= 1:
            fps, fps_n, fps_t = fps_n / (now - fps_t), 0, now
        if own_hwnd is None:
            own_hwnd = win32gui.FindWindow(None, PREVIEW_TITLE) or None
            if own_hwnd:
                set_window_icon(own_hwnd)

        # two-hand detection (slower) only while pinching without the mouse button held:
        # a drag can't turn into a two-hand resize, so dragging gets the faster one-hand detector
        dragging = pinch is not None and pinch["down"]
        detect = detect_two if pinch is not None and not dragging and now - pinch["t"] > TWO_HAND_AFTER_S else detect_one
        hands = [] if paused else detect(frame)
        zooming = False

        if setup:       # nothing is controlled meanwhile: the mouse is yours
            lines = setup.step(now, hands[0] if hands else None, w / h)
            if hands:
                for a, b in CONNECTIONS:
                    cv2.line(frame, (int(hands[0][0][a].x * w), int(hands[0][0][a].y * h)),
                             (int(hands[0][0][b].x * w), int(hands[0][0][b].y * h)), (0, 255, 120), 2)
            cv2.rectangle(frame, (0, 0), (w, int(0.2 * h)), (40, 40, 40), -1)
            for text, y in zip(lines, (0.08, 0.16)):
                cv2.putText(frame, text, (int(0.02 * w), int(y * h)), cv2.FONT_HERSHEY_SIMPLEX, 0.0014 * w,
                            (0, 255, 255), 2)
            cv2.imshow(PREVIEW_TITLE, frame)
            if setup.result:
                end_setup(setup.result, "All set! Your hand is the mouse now")
            if keys():
                break
            continue

        if hands:
            last_seen = now
            # the controlling hand is the one closest to where it was last frame
            if prev_center and len(hands) > 1:
                hands.sort(key=lambda hw: math.dist(palm_center(hw[0]), prev_center))
            lm, wl = hands[0]
            other = hands[1] if len(hands) > 1 else None
            center = palm_center(lm)
            prev_center = center

            for hand, color in ((lm, (0, 255, 120)), (other[0] if other else None, (255, 180, 0))):
                if hand:
                    for a, b in CONNECTIONS:
                        cv2.line(frame, (int(hand[a].x * w), int(hand[a].y * h)),
                                 (int(hand[b].x * w), int(hand[b].y * h)), color, 2)

            # --- pose, debounced ---
            feat = features(wl)
            pose = reader.read(wl, lm, now, w / h)
            old_raw = raw
            if pose != raw:
                raw, raw_since = pose, now
            held = now - raw_since
            if held >= POSE_HOLD_S:
                stable = raw
            # the reader already makes sure a pinch is a pinch: it starts and ends without waiting
            if raw == "pinch" or stable == "pinch":
                stable = raw

            # --- cursor: follows the palm only in cursor poses, frozen while forming other gestures ---
            if raw in CURSOR_POSES and resize is None:
                tx, ty = to_screen(*center)
                sx, sy = fx(tx, now), fy(ty, now)
                if cursor is None or math.hypot(sx - cursor[0], sy - cursor[1]) >= DEADZONE_PX:
                    cursor = (int(round(sx)), int(round(sy)))
                cursor_hist.append((now, cursor))
                while cursor_hist and now - cursor_hist[0][0] > 1.0:
                    cursor_hist.popleft()
            elif cursor is None:
                tx, ty = to_screen(*center)
                cursor = (int(tx), int(ty))
            if raw != old_raw and old_raw in ("open", "point") and raw not in ("open", "point"):
                # a gesture is starting: the hand drifts a little while fingers move,
                # so act where the cursor was just before the movement began
                anchor = cursor_before(now - SETTLE_S, cursor)
                if raw not in CURSOR_POSES:
                    cursor = anchor
                    set_cursor(*cursor)
            elif raw in ("open", "point"):
                anchor = None
            cx, cy = cursor

            # --- two-hand pinch: resize the window (apart = bigger, together = smaller) ---
            other_pose = None
            if other:
                other_pose = reader2.read(other[1], other[0], now, w / h)
                other_seen = now
            else:
                reader2.reset()
            other_dropout = other is None and resize is not None and now - other_seen < LOST_GRACE_S
            mouse_held = pinch is not None and pinch["down"]
            if stable == "pinch" and (other_pose == "pinch" or other_dropout) and not mouse_held:
                zooming = True
                pinch_was_zoom = True
                if resize is None:
                    target = window_at(*(anchor or (cx, cy)), own_hwnd)
                    resize = {"hwnd": None, "scale": 1.0, "full": False}
                    status = "Nothing to resize here"
                    if target:
                        safe(restore_if_maximized, target)
                        try:
                            resize.update(hwnd=target, rect=win32gui.GetWindowRect(target),
                                          work=work_area(target), gap0=None)
                            gap_filter.reset()
                            status = f"Resizing: {title_of(target)}"
                        except Exception as e:
                            print(f"  (skipped: {e})")
                if other is not None and resize["hwnd"]:
                    p1, p2 = pinch_point(lm), pinch_point(other[0])
                    gap = gap_filter(math.hypot((p1[0] - p2[0]) * w, (p1[1] - p2[1]) * h), now)
                    cv2.line(frame, (int(p1[0] * w), int(p1[1] * h)), (int(p2[0] * w), int(p2[1] * h)),
                             (255, 0, 255), 3)
                    if resize["gap0"] is None:
                        resize["gap0"] = max(gap, 1.0)
                    scale = max(gap / resize["gap0"], RESIZE_MIN_SCALE)
                    x, y, ww, hh, full = resized_rect(resize["rect"], scale, resize["work"])
                    safe(win32gui.SetWindowPos, resize["hwnd"], None, x, y, ww, hh,
                         win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE)
                    resize["scale"], resize["full"] = scale, full
                    if scale < MINIMIZE_SCALE:
                        status = "Release to MINIMIZE"
                    elif full:
                        status = "Release to MAXIMIZE"
                    else:
                        status = f"Resizing {scale * 100:.0f}%"
            elif resize is not None:
                # gesture ended: finish the resize
                hwnd = resize["hwnd"]
                if hwnd and resize["scale"] < MINIMIZE_SCALE:
                    l, t, r, b = resize["rect"]   # put the old size back first, so restoring looks normal
                    safe(win32gui.SetWindowPos, hwnd, None, l, t, r - l, b - t,
                         win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE)
                    safe(win32gui.ShowWindow, hwnd, win32con.SW_MINIMIZE)
                    status = f"Minimized: {title_of(hwnd)}"
                elif hwnd and resize["full"]:
                    l, t, r, b = resize["rect"]
                    safe(win32gui.SetWindowPos, hwnd, None, l, t, r - l, b - t,
                         win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE)
                    safe(win32gui.ShowWindow, hwnd, win32con.SW_MAXIMIZE)
                    status = f"Maximized: {title_of(hwnd)}"
                elif hwnd:
                    status = f"Resized to {resize['scale'] * 100:.0f}%"
                resize = None

            # --- pinch and hold = press the left button where you pinched. The cursor stays put
            #     (hands drift while pinching) until you clearly move: then it drags. Letting go
            #     without moving is a normal click, so a slow pinch on the taskbar opens the app. ---
            if stable == "pinch" and not zooming and not pinch_was_zoom:
                if pinch is None:
                    pinch = {"t": now, "c0": center, "start": (cx, cy), "at": anchor or (cx, cy), "down": False,
                             "drag": False}
                age = now - pinch["t"]
                moved = math.dist(center, pinch["c0"])          # palm movement, fraction of the image
                start_drag = moved > DRAG_START
                if not pinch["down"] and (
                        age > TAP_MAX_S or (start_drag and age > DRAG_MOVE_MIN_S)):
                    safe(mouse_down, *pinch["at"])
                    pinch["down"] = True
                    status = "Holding - move to drag, open fingers to let go"
                if pinch["down"] and not pinch["drag"] and start_drag:
                    pinch["drag"] = True
                    pinch["from"], pinch["t_drag"] = (cx, cy), now
                    status = "Dragging - open fingers to drop"
                if pinch["drag"] and not reader.open_frames:   # fingers opening: stay, so it drops right here
                    # follow the hand from where you pinched. The distance moved before the drag
                    # began is caught up over DRAG_CATCHUP_S, so the window ends up under your hand
                    # instead of trailing behind it (no jump at the start either)
                    k = min((now - pinch["t_drag"]) / DRAG_CATCHUP_S, 1.0)
                    ox = pinch["from"][0] + (pinch["start"][0] - pinch["from"][0]) * k
                    oy = pinch["from"][1] + (pinch["start"][1] - pinch["from"][1]) * k
                    dl, dt, sw, sh = desktop()
                    px = min(max(pinch["at"][0] + cx - ox, dl), dl + sw - 1)
                    py = min(max(pinch["at"][1] + cy - oy, dt), dt + sh - 1)
                    pinch["pos"] = (int(px), int(py))
                    safe(mouse_move, *pinch["pos"])
            if stable != "pinch":
                if pinch is not None and pinch["down"]:
                    safe(mouse_up)
                    status = "Released" if pinch["drag"] else "Left click"
                elif pinch is not None and not pinch_was_zoom and raw != "fist" \
                        and feat["index_reach"] > PINCH_REACH and feat["index"] > PINCH_INDEX_MIN:
                    # opened again quickly: a click, where you pinched. Not if the hand is closing
                    # into a fist (index curling in)
                    left_click(pinch["at"])
                pinch, pinch_was_zoom = None, False

            # --- clicks: fire once per gesture, re-armed by an open hand or pointing ---
            if stable in CLICK_POSES and raw == stable and held >= CLICK_HOLD_S and click_armed:
                button, double, text = CLICK_POSES[stable]
                safe(click, cx, cy, button, double)
                click_armed, status = False, text
            # --- pinky up (call-me sign): maximize the window under the cursor, once per gesture ---
            if stable == "pinky" and raw == stable and held >= MAXIMIZE_HOLD_S and click_armed:
                target = window_at(cx, cy, own_hwnd)
                if target:
                    safe(win32gui.ShowWindow, target, win32con.SW_MAXIMIZE)
                    status = f"Maximized: {title_of(target)}"
                else:
                    status = "Nothing to maximize here"
                click_armed = False
            if stable in ("open", "point", "fist", "pinch", "peace", "thumb_up", "thumb_down"):
                click_armed = True     # any clear other gesture re-arms the one-shot finger shapes

            # --- media sign (thumb + index + pinky out): move up / down = volume, left / right = previous /
            #     next track, hold still and let go = play / pause. Keys go to Windows, so any player works ---
            if stable == "media" and raw != "media":
                pass        # fingers are changing: hold everything (a hand dropping away isn't volume down)
            elif stable == "media":
                if media is None:
                    media = {"t": now, "c0": center, "ref": center[1], "used": False, "vol": False}
                    status = "Media: up/down = volume, left/right = track, let go = play/pause"
                dx, dy = center[0] - media["c0"][0], center[1] - media["c0"][1]
                if not media["used"] and abs(dx) > MEDIA_TRACK_DIST and abs(dx) > 1.5 * abs(dy) and not media["vol"]:
                    safe(media_key, VK_MEDIA_NEXT if dx > 0 else VK_MEDIA_PREV)
                    media["used"] = True
                    status = "Next track" if dx > 0 else "Previous track"
                elif not media["used"]:
                    move = media["ref"] - center[1]                    # > 0 = hand went up
                    need = MEDIA_VOL_STEP if media["vol"] else MEDIA_DEADZONE
                    while abs(move) >= need:
                        up = move > 0
                        safe(media_key, VK_VOLUME_UP if up else VK_VOLUME_DOWN)
                        media["ref"] -= need if up else -need
                        media["vol"] = True
                        status = "Volume up" if up else "Volume down"
                        move, need = media["ref"] - center[1], MEDIA_VOL_STEP
            elif media is not None:
                # sign ended: if it was held still (no volume / track change), it was play / pause
                if not media["used"] and not media["vol"] and now - media["t"] >= MEDIA_HOLD_S:
                    safe(media_key, VK_MEDIA_PLAY_PAUSE)
                    status = "Play / pause"
                media = None
                click_armed = False    # tucking the thumb in after it (= rock sign) is not a right click

            # --- peace sign, quick swipe left / right: back / forward (browser, File Explorer...) ---
            if raw == "peace" or stable == "peace":
                if peace_hist and math.dist(peace_hist[-1][1:], center) > SWIPE_MAX_STEP:
                    peace_hist.clear()            # tracking jumped (hand lost and found again): not a swipe
                peace_hist.append((now, center[0], center[1]))
                while peace_hist and now - peace_hist[0][0] > SWIPE_WINDOW_S:
                    peace_hist.popleft()
                if len(peace_hist) >= 3 and now - last_swipe > SWIPE_COOLDOWN_S:
                    dx = peace_hist[-1][1] - peace_hist[0][1]
                    dy = peace_hist[-1][2] - peace_hist[0][2]
                    if abs(dx) > SWIPE_MIN_DIST and abs(dx) > 1.5 * abs(dy):
                        safe(back_forward, dx > 0)
                        status = "Forward" if dx > 0 else "Back"
                        last_swipe, peace_swiped = now, True
                        peace_hist.clear()
            else:
                peace_hist.clear()
                peace_swiped = False

            # --- thumbs up / peace sign: scroll up / down the window under the cursor, faster the longer you hold ---
            if stable in SCROLL_POSES and raw == stable and held >= CLICK_HOLD_S \
                    and not (stable == "peace" and peace_swiped):
                ramp = min((held - CLICK_HOLD_S) / SCROLL_RAMP_S, 1.0)
                speed = SCROLL_SPEED + (SCROLL_MAX - SCROLL_SPEED) * ramp
                scroll_acc += SCROLL_POSES[stable] * speed * min(now - last_frame, 0.1)
                if abs(scroll_acc) >= 30:
                    step = int(scroll_acc)
                    safe(scroll, step)
                    scroll_acc -= step
                status = "Scrolling up" if stable == "thumb_up" else "Scrolling down"
            else:
                scroll_acc = 0.0
            last_frame = now

            # --- fist hold: minimize (not while coming out of / going into a thumbs up/down) ---
            if raw in SCROLL_POSES or stable in SCROLL_POSES or raw in ("pinch", "thumb_down") \
                    or stable in ("pinch", "thumb_down"):
                last_thumb = now
            if stable == "fist" and now - last_thumb < FIST_AFTER_THUMB_S:
                fist_since = None
                status = "..."
            elif stable == "fist":
                if fist_since is None:
                    fist_since, fist_done = now, False
                if not fist_done:
                    left = FIST_HOLD_S - (now - fist_since)
                    status = f"Fist... {max(left, 0):.1f}s"
                    if left <= 0:
                        target = window_at(cx, cy, own_hwnd)
                        if target:
                            safe(win32gui.ShowWindow, target, win32con.SW_MINIMIZE)
                            status = f"Minimized: {title_of(target)}"
                        else:
                            status = "Nothing to minimize here"
                        fist_done = True
            else:
                fist_since = None

            # --- open palm, quick swipe up: maximize (moving left / right only moves the cursor) ---
            if stable == "open":
                if history and math.dist(history[-1][1:3], center) > SWIPE_MAX_STEP:
                    history.clear()               # tracking jumped (hand lost and found again): not a swipe
                history.append((now, center[0], center[1], cx, cy))
                while history and now - history[0][0] > SWIPE_WINDOW_S:
                    history.popleft()
                if len(history) >= 3 and now - last_swipe > SWIPE_COOLDOWN_S:
                    dx = history[-1][1] - history[0][1]
                    dy = history[-1][2] - history[0][2]
                    if dy < -SWIPE_MIN_DIST and abs(dy) > 1.5 * abs(dx):
                        target = window_at(history[0][3], history[0][4], own_hwnd)  # where the swipe began
                        if target:
                            safe(win32gui.ShowWindow, target, win32con.SW_MAXIMIZE)
                            status = f"Maximized: {title_of(target)}"
                        last_swipe = now
                        history.clear()
            else:
                history.clear()

            if resize is None:
                if pinch is not None and pinch["drag"]:
                    pass                                   # mouse_move above places it
                elif pinch is not None or raw == "pinch":
                    set_cursor(*(pinch["at"] if pinch else (anchor or (cx, cy))))  # hold still
                elif raw in CURSOR_POSES:
                    set_cursor(cx, cy)

            label = "RESIZE" if zooming else LABELS.get(stable, "...")
            cv2.circle(frame, (int(center[0] * w), int(center[1] * h)), 8, (0, 255, 255), -1)
            cv2.putText(frame, label, (15, 75), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 255, 255), 3)
        elif not paused and now - last_seen < (HELD_GRACE_S if pinch is not None and pinch["down"] else LOST_GRACE_S):
            pass  # brief tracking dropout: keep grabs/resizes/cursor as they are
        else:
            if pinch is not None and pinch["down"]:
                status = "Released (hand lost)"  # reset_hand() lets go of the button
            elif resize is not None:
                status = "Resize ended (hand lost)"
            reset_hand()
            if paused:
                status = "PAUSED - press P"

        # area of the camera image that maps to your screen
        cv2.rectangle(frame, (int(BOX_X[0] * w), int(BOX_Y[0] * h)), (int(BOX_X[1] * w), int(BOX_Y[1] * h)),
                      (120, 120, 120), 1)
        cv2.putText(frame, status, (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        cv2.putText(frame, f"{fps:.0f} fps", (w - 110, h - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
        cv2.imshow(PREVIEW_TITLE, frame)
        if keys():
            break

    release_mouse()
    cam.stop()
    cv2.destroyAllWindows()


# ---- app helpers -------------------------------------------------------------
APP_ID = "VirtualMouse.GestureControl"
ICON_PATH = os.path.join(HERE, "virtual_mouse.ico")
LOG_PATH = os.path.join(HERE, "virtual_mouse.log")


def set_window_icon(hwnd):
    """Give the preview window the app icon (title bar and taskbar)."""
    if not os.path.exists(ICON_PATH):
        return
    try:
        for size, which in ((16, win32con.ICON_SMALL), (32, win32con.ICON_BIG)):
            icon = win32gui.LoadImage(0, ICON_PATH, win32con.IMAGE_ICON, size, size, win32con.LR_LOADFROMFILE)
            win32gui.SendMessage(hwnd, win32con.WM_SETICON, which, icon)
    except Exception:
        pass


def message_box(text, error=False):
    flags = win32con.MB_OK | (win32con.MB_ICONERROR if error else win32con.MB_ICONINFORMATION)
    win32api.MessageBox(0, text, "Virtual Mouse", flags | win32con.MB_SETFOREGROUND)


def single_instance():
    """True if no other copy of the app is running (two copies would fight over the camera)."""
    import win32event
    import winerror
    global _MUTEX
    _MUTEX = None                           # drop our own handle from an earlier try
    _MUTEX = win32event.CreateMutex(None, False, "Local\\VirtualMouseGestureControl")
    return win32api.GetLastError() != winerror.ERROR_ALREADY_EXISTS


def running_copy():
    """(window, process id, frozen?) of the copy that is already open, or None if it has no window."""
    import win32process
    hwnd = win32gui.FindWindow(None, PREVIEW_TITLE)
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
    """True if that copy was started before this program file was last updated."""
    import win32process
    try:
        handle = win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION, False, pid)
        started = win32process.GetProcessTimes(handle)["CreationTime"].timestamp()
        return started < os.path.getmtime(os.path.abspath(__file__))
    except Exception:
        return False


def take_over():
    """Another copy is already open: show it, or if it froze offer to close it. True = start here."""
    copy = running_copy()
    for _ in range(20):                     # it may still be starting up or closing
        if copy or single_instance():
            break
        time.sleep(0.25)
        copy = running_copy()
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
        safe(win32gui.ShowWindow, hwnd, win32con.SW_RESTORE)
        safe(win32gui.SetForegroundWindow, hwnd)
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


def offer_install():
    """The hand-tracking model isn't here: install.bat was never run, or this was opened inside the ZIP."""
    installer = os.path.join(HERE, "install.bat")
    if not os.path.exists(installer):
        message_box("Virtual Mouse isn't installed yet.\n\nUnzip the whole download first (right-click it, "
                    "Extract All), then double-click install.bat.", error=True)
    elif win32api.MessageBox(0, "Virtual Mouse isn't installed yet.\n\nInstall it now? It takes a few minutes. "
                             "Then open Virtual Mouse from your desktop.", "Virtual Mouse",
                             win32con.MB_YESNO | win32con.MB_ICONQUESTION | win32con.MB_SETFOREGROUND) == win32con.IDYES:
        os.startfile(installer)


def main_app(camera):
    if not os.path.exists(MODEL_PATH):
        offer_install()
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)  # own taskbar entry
    except Exception:
        pass
    if not single_instance() and not take_over():
        return
    try:
        run(camera, fit_hand=not load_hand())
    except SystemExit as e:  # e.g. camera could not be opened
        if e.code not in (None, 0):
            message_box(str(e.code), error=True)
    except Exception:
        import traceback
        with open(LOG_PATH, "a", encoding="utf-8") as fh_:
            fh_.write(time.strftime("\n--- %Y-%m-%d %H:%M:%S ---\n") + traceback.format_exc())
        message_box(f"Virtual Mouse stopped because of an error.\n\nDetails were saved to:\n{LOG_PATH}",
                    error=True)
    finally:
        # a stuck camera driver must not keep the closed app alive in the background
        end = threading.Timer(3.0, os._exit, (0,))
        end.daemon = True
        end.start()
        # make sure the left mouse button is never left stuck down
        if win32api.GetAsyncKeyState(win32con.VK_LBUTTON) & 0x8000:
            mouse_up()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Control windows with hand gestures.")
    ap.add_argument("--camera", type=int, default=None, help="camera number (default: the one last chosen with C, else 0)")
    ap.add_argument("--selftest", action="store_true", help="check camera and model, control nothing")
    ap.add_argument("--record", action="store_true",
                    help="show each gesture for 3 s; saves gesture_samples.json and reports accuracy")
    ap.add_argument("--check", action="store_true", help="re-check accuracy on gesture_samples.json")
    ap.add_argument("--record-taps", action="store_true",
                    help="record 20 s of quick pinches + 20 s of no pinching; saves tap_samples.json")
    ap.add_argument("--record-all", action="store_true",
                    help="full session: pinches low/high/slow/drag, fist, thumbs, edges; saves full_samples.json")
    ap.add_argument("--record-max", action="store_true",
                    help="maximize sign front/back, rock sign front/back, fast drags; saves max_samples.json")
    ap.add_argument("--record-peace", action="store_true",
                    help="peace sign front/back and transitions, three fingers; saves peace_samples.json")
    ap.add_argument("--record-media", action="store_true",
                    help="media sign still/moving, rock sign, peace swipes; saves media_samples.json")
    args = ap.parse_args()
    if args.camera is None:
        args.camera = saved_camera()
    samples_path = os.path.join(HERE, "gesture_samples.json")
    if args.record_media:
        record(args.camera, os.path.join(HERE, "media_samples.json"), MEDIA_POSES, skip_s=0.5, report=False)
    elif args.record_peace:
        record(args.camera, os.path.join(HERE, "peace_samples.json"), PEACE_POSES, skip_s=0.5, report=False)
    elif args.record_max:
        record(args.camera, os.path.join(HERE, "max_samples.json"), MAX_POSES, skip_s=0.5, report=False)
    elif args.record_all:
        record(args.camera, os.path.join(HERE, "full_samples.json"), FULL_POSES, skip_s=0.5, report=False)
    elif args.record_taps:
        record(args.camera, os.path.join(HERE, "tap_samples.json"), TAP_POSES, hold_s=20.0, skip_s=0.5,
               report=False)
    elif args.record:
        record(args.camera, samples_path)
    elif args.check:
        check_samples(samples_path)
    elif args.selftest:
        selftest(args.camera)
    else:
        main_app(args.camera)
