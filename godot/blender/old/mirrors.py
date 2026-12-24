"""The mirror makers: streaks of the sky across their great mirrors, which tell them from plain blue panes."""

from __future__ import annotations

import numpy as np
import old_art as o
from old import crafts_kit as kit

SKY, STREAK = (174, 210, 240), (236, 245, 252)
LEANING = (222, 238, 248)
"""A mirror that leans out over the ground, as on a rack: the sun does not reach it, but it gives back the pale street."""
STREAKS = ((0.30, 0.42), (0.47, 0.51))
"""From where to where along a mirror's rising diagonal each streak of light lies, as shares of it."""


def _between(at: np.ndarray, way: np.ndarray, low: float, high: float) -> np.ndarray:
    """The part of a flat outline that lies from `low` to `high` along `way`."""
    for sign, level in ((1.0, low), (-1.0, -high)):
        far = at @ way * sign - level
        kept = []
        for k in range(len(at)):
            n = (k + 1) % len(at)
            if far[k] >= 0:
                kept.append(at[k])
            if (far[k] >= 0) != (far[n] >= 0):
                kept.append(at[k] + (at[n] - at[k]) * far[k] / (far[k] - far[n]))
        at = np.array(kept)
        if len(at) < 3:
            return at
    return at


@o.mends("mirror_maker", "big_mirror_maker", "mega_mirror_maker")
def _streaks(name: str, parts: list[o.Part]) -> list[o.Part]:
    found = []
    for part in parts:
        if part.finish != "paint" or not kit.like(part.rgb, SKY) or abs(part.n[2]) > 0.4:
            continue
        if part.n[2] < -0.1:
            part.rgb = LEANING
        if o._area(part.at) < 0.7:
            continue
        along = np.cross(kit.Z, part.n)
        way = along / np.linalg.norm(along) - 0.45 * np.cross(part.n, along)
        spans = part.at @ way
        low, long = spans.min(), np.ptp(spans)
        for a, b in STREAKS:
            at = _between(part.at, way, low + a * long, low + b * long)
            if len(at) >= 3:
                found.append(o.Part(at + part.n * 0.012, STREAK, "paint", out=part.n))
    return [*parts, *found]
