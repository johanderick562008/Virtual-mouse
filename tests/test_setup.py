"""Fitting the pinch to a new hand (first start, or the H key). Run: python -m unittest discover -s tests"""
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np

import virtual_mouse as h
from fake_hand import P, fingers, hand

NORMAL = {k: getattr(h, k) for k in ("PINCH_ON", "PINCH_OPEN_MIN", "PINCH_WIDE", "PINCH_REACH", "PINCH_INDEX_MIN",
                                     "PINCH_INDEX_ANGLE", "PINCH_GAP_3D_MAX")}


def seen(world):
    """(picture points, 3D points) as the camera would give them."""
    return [types.SimpleNamespace(x=0.5 + p.x * 1.5, y=0.6 + p.y * 2, z=p.z) for p in world], world


def pinch(gap):
    """A pinch whose fingertips still look this far apart (fraction of the hand size, 0 = touching)."""
    lm = hand(fingers(1, 1, 1, 1))
    lm[4] = P(lm[8].x - gap * 0.0901, lm[8].y, lm[8].z)
    return seen(lm)


def person(setup, gap):
    """What someone following the instructions on the screen shows."""
    if setup.phase == "fist":
        return seen(hand(fingers(0, 0, 0, 0)))
    if setup.phase == "pinch" and setup.cues and 0.3 < person.t - setup.cues[-1] < 1.1:
        return pinch(gap)
    return seen(hand(fingers(1, 1, 1, 1)))


def go_through(setup, gap, seconds=40, show=person):
    person.t = 100.0
    for _ in range(seconds * 30):
        person.t += 1 / 30
        setup.step(person.t, show(setup, gap), 4 / 3)
        if setup.phase in ("done", "again"):
            break
    return setup


class FitPinch(unittest.TestCase):
    def setUp(self):
        h.use_pinch()
        self.addCleanup(h.use_pinch)

    def test_defaults_are_the_values_at_the_top_of_the_file(self):
        for name, value in NORMAL.items():
            self.assertAlmostEqual(getattr(h, name), value, msg=name)

    def test_a_hand_that_already_works_keeps_the_normal_limits(self):
        self.assertEqual(go_through(h.HandSetup(), 0.10).result, (h.PINCH_ON_DEFAULT, 1.0))

    def test_a_wider_pinch_gets_limits_that_recognise_it(self):
        self.assertNotEqual(h.HandReader().read(pinch(0.32)[1], pinch(0.32)[0]), "pinch")
        setup = go_through(h.HandSetup(), 0.32)
        self.assertEqual(setup.phase, "done")
        h.use_pinch(*setup.result)
        reader = h.HandReader()
        for k in range(10):
            reader.read(*reversed(seen(hand(fingers(1, 1, 1, 1)))), 1 + k / 30)
        lm, world = pinch(0.32)
        self.assertEqual(reader.read(world, lm, 1 + 10 / 30), "pinch")

    def test_never_pinching_asks_again_and_changes_nothing(self):
        setup = go_through(h.HandSetup(), 0.9)
        self.assertEqual((setup.phase, setup.result), ("again", None))
        self.assertAlmostEqual(h.PINCH_ON, NORMAL["PINCH_ON"])

    def test_waits_for_a_hand(self):
        setup = go_through(h.HandSetup(), 0.1, seconds=10, show=lambda *a: None)
        self.assertEqual(setup.phase, "wait")

    def test_saved_file(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(h, "HAND_FILE", os.path.join(folder, "hand.json")):
            self.assertFalse(h.load_hand())
            h.save_hand(0.33, 0.92)
            self.assertTrue(h.load_hand())
            self.assertAlmostEqual(h.PINCH_ON, 0.33)
            h.use_pinch()
            for bad in ("", "[]", "null", '{"on": 9, "bend": 1}', '{"on": NaN, "bend": 1}', '{"on": "x", "bend": 1}'):
                Path(h.HAND_FILE).write_text(bad)
                self.assertFalse(h.load_hand(), bad)
                self.assertAlmostEqual(h.PINCH_ON, NORMAL["PINCH_ON"])


class SetupInTheApp(unittest.TestCase):
    """The real app loop: the mouse must be left alone until the setup is over."""

    def run_app(self, key_at=None, seconds=30, gap=0.32):
        actions, saved, setups, clock = [], [], [], {"t": 100.0}
        keep = lambda name: lambda *a, **k: actions.append((name, setups[-1].phase))

        class Setup(h.HandSetup):
            def __init__(self, *a):
                super().__init__(*a)
                setups.append(self)

        class Camera:
            def __init__(self, index): pass
            def next(self, last, timeout=2.0):
                clock["t"] += 1 / 30
                return last + 1, np.zeros((480, 640, 3), np.uint8)
            def stop(self): pass

        def detect(self, frame):
            person.t = clock["t"]
            return [person(setups[-1], gap)]

        def key(ms):
            if clock["t"] > 100 + seconds:
                return ord("q")
            return ord(key_at.pop(0)[1]) if key_at and clock["t"] > 100 + key_at[0][0] else 0xFF

        patches = [mock.patch.object(h, n, keep(n)) for n in
                   ("set_cursor", "click", "mouse_down", "mouse_up", "mouse_move", "scroll", "media_key", "back_forward")]
        patches += [mock.patch.object(h.cv2, n, lambda *a, **k: None) for n in
                    ("namedWindow", "resizeWindow", "setWindowProperty", "imshow", "destroyAllWindows")]
        patches += [mock.patch.object(h, "HandSetup", Setup), mock.patch.object(h, "Camera", Camera),
                    mock.patch.object(h, "Detector", type("D", (), {"__init__": lambda s, n=1: None, "__call__": detect})),
                    mock.patch.object(h, "save_hand", lambda *a: saved.append(a)),
                    mock.patch.object(h, "window_at", lambda *a: None),
                    mock.patch.object(h, "ctypes", mock.MagicMock()), mock.patch.object(h, "print", lambda *a: None, create=True),
                    mock.patch.object(h.win32gui, "FindWindow", lambda *a: 0),
                    mock.patch.object(h.cv2, "getWindowProperty", lambda *a: 1), mock.patch.object(h.cv2, "waitKey", key),
                    mock.patch.object(h, "time", types.SimpleNamespace(time=lambda: clock["t"], sleep=lambda s: None))]
        self.addCleanup(h.use_pinch)
        h.use_pinch()
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        h.ctypes.windll.user32.GetDoubleClickTime.return_value = 500
        h.run(0, fit_hand=True)
        return actions, saved, setups

    def test_whole_setup_then_control(self):
        actions, saved, setups = self.run_app()
        self.assertEqual(len(saved), 1)
        self.assertGreater(saved[0][0], h.PINCH_ON_DEFAULT)
        self.assertTrue(actions, "the hand should move the mouse once the setup is done")
        self.assertEqual({phase for _, phase in actions}, {"done"}, "nothing may be controlled during the setup")

    def test_skip_and_redo(self):
        _, saved, setups = self.run_app(key_at=[(2, "s"), (4, "h"), (6, "s")], seconds=8)
        self.assertEqual(saved, [(h.PINCH_ON_DEFAULT, 1.0)] * 2)
        self.assertEqual(len(setups), 2)


if __name__ == "__main__":
    unittest.main()
