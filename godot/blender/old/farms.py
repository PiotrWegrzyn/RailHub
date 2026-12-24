"""Ground trodden bare or laid round what stands on the land: farmsteads, the fishermen's places, the beekeeper's."""

import math

import old_art as o

from railroads.ui.pixel.art import farms, fishery

TURNS = [2 * math.pi * k / 16 for k in range(16)]


def _round_of(blob, turn=0.0) -> list[tuple[float, float, float]]:
    """The outline on the ground of an ellipse of the picture."""
    left, top, right, bottom = blob
    x, y, rx, ry = (left + right) / 2, (top + bottom) / 2, (right - left) / 2, (bottom - top) / 2
    spots = [o.place(x + rx * math.cos(t), y + ry * math.sin(t), upright=False)[0] for t in TURNS]
    return [(*o.turned(u, v, turn), 0.0) for u, v, _ in spots]


def _trodden(blobs, surface, strength, turn=0.0) -> None:
    for blob in blobs:
        o.note(
            "ground", at=_round_of(blob, turn), surface=surface, kerb=False, bare=min(1.0, strength)
        )


@o.catches(farms._laid)
def _laid(p, blobs, surface, strength=1.0, blur=0.5, seed=3) -> None:
    _trodden(blobs, surface, strength)


@o.catches(farms._floored)
def _floored(p, outline, surface, seed=3) -> None:
    at = [o.place(x, y, upright=False)[0] for x, y in outline]
    o.note("ground", at=at, surface=surface, kerb=True)


def _under_a_model(p, blobs, surface, strength, *how) -> None:
    """A fisherman's place is a lit model, which stands square here, while the ground under it is laid turned as its hexagon was."""
    _trodden(blobs, surface, strength, o.HEX_TURN)
    with o.muted():
        farms._laid(p, blobs, surface, strength, *how)


fishery._laid = _under_a_model
