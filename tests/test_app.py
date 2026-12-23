"""Drives the real app loop with a scripted fake hand and a fake camera. No mouse, window or webcam
is touched: every OS call is replaced with a recorder. Run: python -m unittest"""
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np

import virtual_mouse as h
from fake_hand import fingers, hand, thumb

OPEN = lambda: hand(fingers(1, 1, 1, 1))
PINCH = lambda: hand(fingers(1, 1, 1, 1), pinch=True)
FIST = lambda: hand(fingers(0, 0, 0, 0))
THUMB_UP = lambda: thumb("up")
THUMB_TUCKED = lambda: thumb("tucked")
PEACE = lambda: hand(fingers(1, 1, 0, 0))
MEDIA = lambda: hand(fingers(1, 0, 0, 1))
ROCK = lambda: hand(fingers(1, 0, 0, 1), tucked=True)

# (pose, frames held, horizontal drift per frame, [vertical drift per frame])
SCRIPT = [
    (OPEN, 15, 0), (PINCH, 5, 0), (OPEN, 12, 0),                 # quick pinch -> left click
    (PINCH, 25, 0.006), (OPEN, 12, 0),                            # pinch while moving -> drag
    (FIST, 25, 0), (OPEN, 12, 0),                                 # fist held -> minimize
    (THUMB_UP, 25, 0), (OPEN, 10, 0),                              # thumbs up -> scroll up
    (PEACE, 25, 0), (OPEN, 10, 0),                                 # peace sign -> scroll down
    (MEDIA, 20, 0), (OPEN, 12, 0),                                 # media sign held still -> play / pause
    (ROCK, 20, 0), (OPEN, 12, 0),                                  # rock sign -> right click
    (PEACE, 10, -0.03), (OPEN, 40, 0),                             # peace sign swiped left -> back
]


class AppLoop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = events = []
        h.mouse_down = lambda x, y: events.append(("down", x, y))
        h.mouse_up = lambda: events.append(("up",))
        h.mouse_move = lambda x, y: events.append(("move", x, y))
        h.click = lambda x, y, button="left", double=False: events.append(("click", button, double))
        h.scroll = lambda amount: events.append(("scroll", amount))
        h.media_key = lambda vk: events.append(("media", vk))
        h.back_forward = lambda forward: events.append(("nav", forward))
        h.window_at = lambda x, y, own: 4242
        h.title_of = lambda hwnd: "TestWindow"
        h.set_cursor = lambda x, y: None
        h.win32gui.ShowWindow = lambda w, cmd: events.append(("show", w, cmd))
        h.win32gui.FindWindow = lambda a, b: 0
        h.ctypes.windll.shcore.SetProcessDpiAwareness = lambda v: None
        for name in ("namedWindow", "resizeWindow", "setWindowProperty", "imshow", "destroyAllWindows"):
            setattr(h.cv2, name, lambda *a, **k: None)
        h.cv2.getWindowProperty = lambda *a: 1

        clock = {"t": 0.0}
        h.time = types.SimpleNamespace(time=lambda: clock["t"], sleep=lambda s: None,
                                        strftime=__import__("time").strftime)
        frames = []
        for build, n, dx, *dy in SCRIPT:
            for k in range(n):
                frames.append((build, dx * k, (dy[0] if dy else 0) * k))
        position = {"i": 0}

        class FakeCamera:
            def __init__(self, index):
                pass

            def next(self, last_id, timeout=2.0):
                clock["t"] += 1 / 30
                return last_id + 1, np.zeros((480, 640, 3), np.uint8)

            def stop(self):
                pass

        class FakeDetector:
            def __init__(self, num_hands=1):
                pass

            def __call__(self, frame):
                i = position["i"]
                if i >= len(frames):
                    return []
                build, shift, shift_y = frames[i]
                position["i"] += 1
                world = build()
                image = [types.SimpleNamespace(x=0.5 + p.x * 2 + shift, y=0.45 + p.y * 2 + shift_y, z=p.z)
                         for p in world]
                return [(image, world)]

        h.Camera, h.Detector = FakeCamera, FakeDetector
        h.cv2.waitKey = lambda ms: ord("q") if position["i"] >= len(frames) else 0xFF
        h.print = lambda *a, **k: None
        h.run(0)

    def test_quick_pinch_is_a_left_click(self):
        self.assertIn(("click", "left", False), self.events)

    def test_moving_pinch_drags(self):
        moves = [e for e in self.events if e[0] == "move"]
        self.assertGreater(len(moves), 0, "dragging should move the cursor while the button is held")

    def test_every_press_is_released(self):
        downs = sum(1 for e in self.events if e[0] == "down")
        ups = sum(1 for e in self.events if e[0] == "up")
        self.assertEqual(downs, ups, "a mouse button must never be left stuck down")

    def test_fist_minimizes(self):
        self.assertIn(("show", 4242, 6), self.events)      # SW_MINIMIZE

    def test_thumbs_up_and_peace_sign_scroll(self):
        self.assertTrue(any(e[0] == "scroll" and e[1] > 0 for e in self.events), "thumbs up should scroll up")
        self.assertTrue(any(e[0] == "scroll" and e[1] < 0 for e in self.events), "peace sign should scroll down")

    def test_media_sign_plays_or_pauses(self):
        self.assertIn(("media", h.VK_MEDIA_PLAY_PAUSE), self.events)

    def test_rock_sign_is_a_right_click(self):
        self.assertIn(("click", "right", False), self.events)

    def test_peace_swipe_left_goes_back(self):
        self.assertIn(("nav", False), self.events)


if __name__ == "__main__":
    unittest.main()
