"""What the farmsteads drawn as lit models (railroads.ui.pixel.art.lit_scene) share: where their
buildings stand along the two edges of the hex meeting at the top corner of their field
(railroads.ui.pixel.art.yards), and how a farmstead's picture is put together.

x runs across the picture and y down it towards the viewer, in metres from the farmstead's spot. A
building is made round its own middle with its front at +v, and stands along the left edge turned
LEFT or along the right one turned RIGHT, its front to the field."""

import math
import random
from collections.abc import Callable, Sequence

from PIL import Image

from railroads.ui.pixel.art.estates import _smoke
from railroads.ui.pixel.art.farms import _laid
from railroads.ui.pixel.art.lit_scene import Flat, Part, Scene, Vec, drawn, lit
from railroads.ui.pixel.art.painter import Painter, Sprite, drawn_at, fineness, ground_turn
from railroads.ui.pixel.art.parts import METRE, SCALE
from railroads.ui.pixel.art.yards import (
    EDGE_LEFT,
    EDGE_RIGHT,
    INSET,
    INWARD_LEFT,
    INWARD_RIGHT,
    TOP,
)

LEFT, RIGHT = -30.0, 30.0
# Units of a Painter to a metre across the ground, and up, as a lit model shows them.
ACROSS = math.sqrt(2) * METRE
UP = ACROSS * math.sqrt(3) / 2


def by_left(along: float, deep: float) -> Flat:
    """The ground `along` metres down the hex's top left edge from the corner and `deep` metres in
    from the line the farm's buildings stand along."""
    return _by(EDGE_LEFT, INWARD_LEFT, along, deep)


def by_right(along: float, deep: float) -> Flat:
    """The same down the hex's top right edge."""
    return _by(EDGE_RIGHT, INWARD_RIGHT, along, deep)


def _by(edge: Flat, inward: Flat, along: float, deep: float) -> Flat:
    corner = -TOP + INSET / math.sin(math.pi / 3)
    return edge[0] * along + inward[0] * deep, corner + edge[1] * along + inward[1] * deep


def farmstead(
    build: Callable[[Scene], None],
    trodden: Sequence[tuple[float, float, float]],
    smoking: Sequence[Vec] = (),
) -> Sprite:
    """The picture of the farmstead `build` makes: its model lit and laid over the ground trodden
    bare in rounds (x, y, radius), with smoke drifting from the tops of its chimneys (x, y, z)."""
    s = Scene()
    build(s)
    layers = [drawn(lit(s, ground_turn()), Part.WHOLE)]
    with drawn_at(fineness() * SCALE):
        ground = Painter(60, 54, (30, 34))
        blobs = [
            ((x - r) * ACROSS, (y - r) * ACROSS / 2, (x + r) * ACROSS, (y + r) * ACROSS / 2)
            for x, y, r in trodden
        ]
        _laid(ground, blobs, "earth", 0.6, 0.5)
        layers.insert(0, ground.sprite())
        if smoking:
            haze = Painter(60, 54, (30, 34))
            for k, (x, y, z) in enumerate(smoking):
                _smoke(haze, x * ACROSS, y * ACROSS / 2 - z * UP, random.Random(7 + k))
            layers.append(haze.sprite())
    return _over(layers)


def _over(layers: Sequence[Sprite]) -> Sprite:
    """Sprites laid over one another, each by its anchor."""
    ax, ay = (max(layer.anchor[k] for layer in layers) for k in range(2))
    wide = max(ax - layer.anchor[0] + layer.image.width for layer in layers)
    high = max(ay - layer.anchor[1] + layer.image.height for layer in layers)
    image = Image.new("RGBA", (wide, high))
    for layer in layers:
        image.alpha_composite(layer.image, (ax - layer.anchor[0], ay - layer.anchor[1]))
    return Sprite(image, (ax, ay))
