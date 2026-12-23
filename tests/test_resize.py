"""Window-resize math for the two-handed pinch: pure numbers, no real windows. Run: python -m unittest"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import virtual_mouse as h

WORK = (0, 0, 1920, 1032)
RECT = (500, 300, 1300, 800)   # 800x500, centre (900, 550)


class ResizedRect(unittest.TestCase):
    def test_growing_keeps_the_centre(self):
        x, y, w, hh, full = h.resized_rect(RECT, 1.5, WORK)
        self.assertEqual((w, hh), (1200, 750))
        self.assertAlmostEqual(x + w / 2, 900, delta=1)
        self.assertAlmostEqual(y + hh / 2, 550, delta=1)

    def test_shrinking(self):
        _, _, w, hh, _ = h.resized_rect(RECT, 0.5, WORK)
        self.assertEqual((w, hh), (400, 250))

    def test_never_smaller_than_the_minimum(self):
        _, _, w, hh, _ = h.resized_rect(RECT, 0.25, WORK)
        self.assertEqual((w, hh), (h.MIN_W, h.MIN_H))

    def test_clamps_to_the_screen_and_flags_maximize(self):
        x, y, w, hh, full = h.resized_rect(RECT, 4, WORK)
        self.assertEqual((x, y, w, hh, full), (0, 0, 1920, 1032, True))

    def test_near_a_corner_stays_on_screen(self):
        x, y, w, hh, _ = h.resized_rect((1500, 700, 1900, 1000), 2, WORK)
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)
        self.assertLessEqual(x + w, 1920)
        self.assertLessEqual(y + hh, 1032)


if __name__ == "__main__":
    unittest.main()
