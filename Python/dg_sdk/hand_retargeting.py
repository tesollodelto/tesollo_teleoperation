"""Python port of HandRetargeting.cpp/.hpp. Angles are in degrees."""
import json
import math
from pathlib import Path


class HandRetargeting:
    def __init__(self):
        self.right = None
        self.left = None

    @staticmethod
    def _load(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                obj = json.load(f)
            result = {}
            for finger in ('thumb', 'pinky'):
                data = obj['fingers'][finger]
                W, b = data['matrix_W'], data['bias_b']
                if not isinstance(W, list) or len(W) != 4 or not isinstance(b, list) or len(b) != 4:
                    return None
                if any(not isinstance(row, list) or len(row) != 4 for row in W):
                    return None
                W = [[float(v) for v in row] for row in W]
                b = [float(v) for v in b]
                if not all(math.isfinite(v) for row in W for v in row) or not all(math.isfinite(v) for v in b):
                    return None
                result[finger] = (W, b)
            return result
        except (OSError, ValueError, TypeError, KeyError, OverflowError):
            return None

    def initialize(self, right_json_path='Calibration_R.json', left_json_path='Calibration_L.json'):
        self.right = self._load(right_json_path)
        self.left = self._load(left_json_path)
        return self.right is not None and self.left is not None

    def compute_right(self, ergonomics):
        return self._compute(ergonomics, self.right, True)

    def compute_left(self, ergonomics):
        return self._compute(ergonomics, self.left, False)

    @staticmethod
    def _compute(ergonomics, cal, right):
        if cal is None or ergonomics is None or len(ergonomics) != 40:
            return None
        offset = 20 if right else 0
        try:
            e = [float(v) for v in ergonomics[offset:offset + 20]]
            if not all(math.isfinite(v) for v in e):
                return None
            result = [0.0] * 20
            if right:
                lo = [-31, 0, 0, 0, -30, 0, 0, 0, -15, 0, 0, 0]
                hi = [20, 115, 90, 90, 30, 115, 90, 90, 32, 110, 90, 90]
                t_lo, t_hi = [-22, -155, -90, -90], [77, 0, 90, 90]
                p_lo, p_hi = [0, -15, 0, 0], [60, 90, 90, 90]
            else:
                lo = [-20, 0, -90, -90, -30, 0, -90, -90, -15, 0, -90, -90]
                hi = [31, 115, 90, 90, 30, 115, 90, 90, 15, 110, 90, 90]
                t_lo, t_hi = [-77, 0, -90, -90], [22, 155, 0, 0]
                p_lo, p_hi = [-60, -90, 0, 0], [0, 15, 90, 90]
            for i in range(12):
                value = e[4 + i]
                if right and i % 4 == 0:
                    value = -value
                result[4 + i] = max(lo[i], min(hi[i], value))
            thumb_W, thumb_b = cal['thumb']
            pinky_W, pinky_b = cal['pinky']
            for j in range(4):
                thumb = thumb_b[j]
                pinky = pinky_b[j]
                for k in range(4):
                    thumb += thumb_W[j][k] * e[k]
                    pinky += pinky_W[j][k] * e[16 + k]
                if not math.isfinite(thumb) or not math.isfinite(pinky):
                    return None
                result[j] = max(t_lo[j], min(t_hi[j], thumb))
                result[16 + j] = max(p_lo[j], min(p_hi[j], pinky))
            return result
        except (TypeError, ValueError, OverflowError, IndexError):
            return None

    # Optional compatibility aliases matching the C++ interface.
    Initialize = initialize
    ComputeRight = compute_right
    ComputeLeft = compute_left
