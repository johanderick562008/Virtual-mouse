"""Gesture recognition on synthetic hand shapes: no camera, no recorded data. Run: python -m unittest"""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import virtual_mouse as h
from fake_hand import fingers, hand, thumb

TILTS = (0.0, 0.6, -0.6)     # radians the hand is rotated toward/away from the camera


class GestureRecognition(unittest.TestCase):
    def read(self, lm):
        return h.HandReader().read(lm)

    def test_static_poses(self):
        cases = {
            "open": fingers(1, 1, 1, 1), "point": fingers(1, 0, 0, 0), "peace": fingers(1, 1, 0, 0),
            "three": fingers(1, 1, 1, 0), "fist": fingers(0, 0, 0, 0),
        }
        for tilt in TILTS:
            for want, straight in cases.items():
                with self.subTest(want=want, tilt=tilt):
                    self.assertEqual(self.read(hand(straight, tilt=tilt)), want)

    def test_rock_and_media_differ_by_thumb(self):
        rock = hand(fingers(1, 0, 0, 1), tucked=True)
        media = hand(fingers(1, 0, 0, 1))
        self.assertEqual(self.read(rock), "rock")
        self.assertEqual(self.read(media), "media")

    def test_pinky_is_the_maximize_sign(self):
        self.assertEqual(self.read(hand(fingers(0, 0, 0, 1))), "pinky")

    def test_pinch_with_other_fingers_open_or_curled(self):
        for tilt in TILTS:
            with self.subTest(tilt=tilt):
                self.assertEqual(self.read(hand(fingers(1, 1, 1, 1), pinch=True, tilt=tilt)), "pinch")

    def test_fist_with_thumb_near_index_is_not_a_pinch(self):
        lm = hand(fingers(0, 0, 0, 0))
        lm[4] = h_lm_tip(lm)
        self.assertEqual(self.read(lm), "fist")

    def test_thumbs(self):
        for want, direction, tilt in [("thumb_up", "up", 0.0), ("thumb_down", "down", 0.0),
                                       ("thumb_up", "up", 0.5), ("fist", "tucked", 0.0)]:
            with self.subTest(want=want, direction=direction):
                self.assertEqual(self.read(thumb(direction, tilt)), want)
        self.assertNotIn(self.read(thumb("side")), ("thumb_up", "thumb_down"))


class CursorSmoothing(unittest.TestCase):
    def test_reduces_jitter_and_tracks_movement(self):
        random.seed(1)
        f = h.OneEuro()
        still = [f(500 + random.gauss(0, 6), i / 30) for i in range(60)]
        jitter_out = (sum((v - 500) ** 2 for v in still[20:]) / 40) ** 0.5
        self.assertLess(jitter_out, 6.0, "smoothing should reduce jitter while the hand is still")

        f.reset()
        moving = [f(i * 40.0, i / 30) for i in range(30)]     # moves at a constant speed
        lag = 29 * 40.0 - moving[-1]
        self.assertLess(lag, 200, "smoothing should not lag far behind a moving hand")


def h_lm_tip(lm):
    """Thumb tip placed right at the index fingertip (as if touching)."""
    from fake_hand import P
    return P(lm[8].x, lm[8].y, lm[8].z)


if __name__ == "__main__":
    unittest.main()
