"""The amusement park and the Olympic stadium, which measure their ground from the middle of the cell, x across the picture and
y towards the viewer, and are laid out along the sides of the cell."""

import math

import numpy as np
import old_art as o

from railroads.ui.pixel.art import fun_and_games as fun

ROOT2 = math.sqrt(2.0)
SPOT = 0.45
"""How big the squares are, in metres, that a painted ground is laid in."""


def _at(x: float, y: float, z: float = 0.0) -> tuple[o.N, o.N]:
    return o.pinned(((x + y) / ROOT2, (x - y) / ROOT2, z))


fun._fg_at = _at


@o.catches(fun._fg_paved)
def _paved(p, shapes, surface, seed=0) -> None:
    for shape in shapes:
        if len(shape) >= 3:
            o.note(
                "ground", at=[o.place(*_at(x, y))[0] for x, y in shape], surface=surface, kerb=True
            )


@o.catches(fun._fg_painted)
def _painted(p, shape, paint, z=0.0) -> None:
    """Ground painted spot by spot, such as a pitch with its lines, in squares; those alike side by side are one."""
    xs, ys = zip(*shape, strict=True)
    cols = np.arange(min(xs) + SPOT / 2, max(xs), SPOT)
    rows = np.arange(min(ys) + SPOT / 2, max(ys), SPOT)
    x, y = np.meshgrid(cols, rows)
    colours = np.clip(np.asarray(paint(x.astype(np.float32), y.astype(np.float32))), 0, 255)
    inside = np.ones(x.shape, bool)
    twice = sum(
        a[0] * b[1] - b[0] * a[1] for a, b in zip(shape, [*shape[1:], shape[0]], strict=True)
    )
    for (x0, y0), (x1, y1) in zip(shape, [*shape[1:], shape[0]], strict=True):
        inside &= ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) * (1 if twice > 0 else -1) >= 0
    for j, row in enumerate(rows):
        k = 0
        while k < len(cols):
            if not inside[j, k]:
                k += 1
                continue
            end = k + 1
            while (
                end < len(cols)
                and inside[j, end]
                and np.abs(colours[j, end] - colours[j, k]).max() < 9
            ):
                end += 1
            left, right = cols[k] - SPOT / 2, cols[end - 1] + SPOT / 2
            low, high = row - SPOT / 2, row + SPOT / 2
            corners = [(left, low), (right, low), (right, high), (left, high)]
            shade = [int(c) for c in colours[j, k:end].mean(axis=0)]
            o.note(
                "poly",
                at=[o.place(*_at(a, b, z))[0] for a, b in corners],
                known=True,
                rgb=shade,
                fine=False,
            )
            k = end


o.stands("amusement_park", "olympic_stadium", turned=o.HEX_TURN)
