"""Synthetic hand landmarks for tests: no recording of a real person, no camera needed.

Coordinates follow MediaPipe's hand landmark layout (21 points, metres, palm facing the camera).
"""
import math


class P:
    def __init__(self, x, y, z=0.0):
        self.x, self.y, self.z = x, y, z


def _tilt(points, angle):
    """Rotate every point around the wrist, to test that angle math survives the hand tilting."""
    c, s = math.cos(angle), math.sin(angle)
    for p in points:
        p.y, p.z = p.y * c - p.z * s, p.y * s + p.z * c


def hand(straight, pinch=False, tilt=0.0, tucked=False):
    """Fake 3D world landmarks. `straight`: dict finger name -> True/False (up / folded)."""
    import virtual_mouse as h
    lm = [P(0, 0, 0) for _ in range(21)]
    xs = {"index": -0.03, "middle": -0.01, "ring": 0.01, "pinky": 0.03}
    for f, (mcp, pip, tip) in h.FINGERS.items():
        x = xs[f]
        lm[mcp] = P(x, -0.085, 0)
        if straight[f]:
            lm[pip] = P(x, -0.115, 0); lm[pip + 1] = P(x, -0.135, 0); lm[tip] = P(x, -0.155, 0)
        else:  # curled toward the palm
            lm[pip] = P(x, -0.110, -0.010); lm[pip + 1] = P(x, -0.100, -0.030); lm[tip] = P(x, -0.085, -0.030)
    lm[1], lm[2], lm[3] = P(-0.03, -0.02, 0), P(-0.05, -0.04, 0), P(-0.06, -0.06, 0)
    lm[4] = P(lm[8].x + 0.008, lm[8].y + 0.008, lm[8].z) if pinch else P(-0.08, -0.07, 0)
    if not pinch and (tucked or not any(straight.values())):  # a real fist tucks the thumb over the fingers
        lm[2], lm[3], lm[4] = P(-0.05, -0.06, -0.02), P(-0.035, -0.08, -0.02), P(-0.01, -0.085, -0.02)
    if tilt:
        _tilt(lm, tilt)
    return lm


def fingers(index, middle, ring, pinky):
    """Shorthand for hand()'s `straight` dict."""
    return {"index": index, "middle": middle, "ring": ring, "pinky": pinky}


def thumb(direction, tilt=0.0):
    """Closed hand with the thumb pointing up, down, sideways, or tucked across the fingers."""
    lm = hand(fingers(0, 0, 0, 0))
    pts = {"up": [(-0.04, -0.03), (-0.05, -0.07), (-0.055, -0.10), (-0.06, -0.13)],
           "side": [(-0.04, -0.03), (-0.08, -0.05), (-0.11, -0.055), (-0.14, -0.06)],
           "tucked": [(-0.04, -0.03), (-0.05, -0.06), (-0.035, -0.08), (-0.01, -0.085)]}
    key = "up" if direction in ("up", "down") else direction
    for j, (x, y) in zip((1, 2, 3, 4), pts[key]):
        lm[j] = P(x, y, -0.02 if key == "tucked" else 0.0)
    if direction == "down":  # turn the whole hand upside down
        for p in lm:
            p.x, p.y = -p.x, -p.y
    if tilt:
        _tilt(lm, tilt)
    return lm
