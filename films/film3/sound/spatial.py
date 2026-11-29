"""Small 3D VBAP panner driven by Film III's source-derived room profile."""

from itertools import combinations
import json
from pathlib import Path

import numpy as np


PROFILE_PATH = Path(__file__).resolve().parents[1] / "rig" / "reference-room-profile.json"


def load_profile(path=PROFILE_PATH):
    with Path(path).open("r", encoding="utf-8") as stream:
        return json.load(stream)


def slerp_direction(start, end, amount):
    """Interpolate two unit directions along the shorter great-circle arc."""
    a = np.asarray(start, dtype=np.float64)
    b = np.asarray(end, dtype=np.float64)
    if a.shape != (3,) or b.shape != (3,):
        raise ValueError("directions must be 3D vectors")
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na < 1e-12 or nb < 1e-12:
        raise ValueError("direction vectors must be non-zero")
    a, b = a / na, b / nb
    u = float(np.clip(amount, 0.0, 1.0))
    dot = float(np.clip(np.dot(a, b), -1.0, 1.0))
    angle = np.arccos(dot)
    if angle < 1e-8:
        return a.copy()
    sine = np.sin(angle)
    value = (np.sin((1.0 - u) * angle) / sine) * a + (np.sin(u * angle) / sine) * b
    return value / np.linalg.norm(value)


class VBAPPanner:
    """Three-speaker vector-base panner for the seven directional outputs.

    LFE is deliberately excluded and must be authored as a separate bus.
    The profile is reference geometry, not a live-validated channel map.
    """

    def __init__(self, profile=None):
        self.profile = load_profile() if profile is None else profile
        orders = self.profile["audio_orders"]
        self.names = tuple(orders["vbap_direction_order"])
        speaker_map = {entry["name"]: entry for entry in self.profile["speakers"]}
        self.vectors = np.asarray(
            [speaker_map[name]["direction"] for name in self.names],
            dtype=np.float64,
        )
        self.vectors /= np.linalg.norm(self.vectors, axis=1)[:, None]
        self._sectors = []
        for ids in combinations(range(len(self.names)), 3):
            matrix = self.vectors[list(ids)].T
            determinant = float(np.linalg.det(matrix))
            if abs(determinant) < 1e-7:
                continue
            condition = float(np.linalg.cond(matrix))
            self._sectors.append((ids, matrix, condition))
        if not self._sectors:
            raise ValueError("room profile contains no usable 3D VBAP sectors")

    def pan(self, direction):
        """Return seven non-negative, power-normalised speaker gains."""
        target = np.array(direction, dtype=np.float64, copy=True)
        if target.shape != (3,) or not np.all(np.isfinite(target)):
            raise ValueError("target must be a finite 3D direction")
        norm = float(np.linalg.norm(target))
        if norm < 1e-12:
            raise ValueError("target direction must be non-zero")
        target /= norm

        # Exact speaker directions should remain exactly localised.
        dots = self.vectors @ target
        nearest = int(np.argmax(dots))
        if dots[nearest] > 1.0 - 1e-10:
            result = np.zeros(len(self.names), dtype=np.float64)
            result[nearest] = 1.0
            return result

        candidates = []
        for ids, matrix, condition in self._sectors:
            gains = np.linalg.solve(matrix, target)
            if np.min(gains) >= -1e-8:
                gains = np.maximum(gains, 0.0)
                power = float(np.linalg.norm(gains))
                if power > 1e-12:
                    gains /= power
                    # Prefer a well-centred sector, then the better-conditioned matrix.
                    candidates.append((float(np.min(gains)), -condition, ids, gains))

        if not candidates:
            raise ValueError(
                "target direction is outside the positive span of this room's seven speakers"
            )

        _, _, ids, sector_gains = max(candidates, key=lambda item: (item[0], item[1]))
        output = np.zeros(len(self.names), dtype=np.float64)
        output[list(ids)] = sector_gains
        return output
