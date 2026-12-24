"""Ground trodden bare or laid round what stands on the land: farmsteads, the fishermen's places, the beekeeper's."""

import math

import old_art as o

from railroads.ui.pixel.art import farms

TURNS = [2 * math.pi * k / 16 for k in range(16)]


def _round_of(blob) -> list[tuple[float, float, float]]:
    """The outline on the ground of an ellipse of the picture."""
    left, top, right, bottom = blob
    x, y, rx, ry = (left + right) / 2, (top + bottom) / 2, (right - left) / 2, (bottom - top) / 2
    spots = [o.place(x + rx * math.cos(t), y + ry * math.sin(t), upright=False)[0] for t in TURNS]
    return [(u, v, 0.0) for u, v, _ in spots]


def _trodden(blobs, surface, strength) -> None:
    for blob in blobs:
        o.note("ground", at=_round_of(blob), surface=surface, kerb=False, bare=min(1.0, strength))


@o.catches(farms._laid)
def _laid(p, blobs, surface, strength=1.0, blur=0.5, seed=3) -> None:
    _trodden(blobs, surface, strength)


@o.catches(farms._floored)
def _floored(p, outline, surface, seed=3) -> None:
    at = [o.place(x, y, upright=False)[0] for x, y in outline]
    o.note("ground", at=at, surface=surface, kerb=True)


o.stands(
    *(
        "farm",
        "hop_garden",
        "sugar",
        "sugar_beet",
        "potato_farm",
        "maize_field",
        "cotton_field",
        "soy_field",
        "flax_field",
    ),
    *(
        "rice_paddy",
        "orchard",
        "orange_farm",
        "bananas",
        "date_palms",
        "vineyard",
        "coffee_plantation",
        "tea_plantation",
    ),
    *(
        "rubber_plantation",
        "cocoa_plantation",
        "cattle_ranch",
        "sheep_farm",
        "pig_farm",
        "chicken_farm",
        "mink_farm",
    ),
    turned=o.HEX_TURN,
)
