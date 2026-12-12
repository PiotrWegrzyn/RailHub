import numpy as np
import pytest

from railroads.ui.pixel.art.lit_scene import Scene
from railroads.ui.pixel.art.street_life import PASSERS, _built, passer_name
from railroads.ui.pixel.sheet import ByteSheet, SpriteSheet


@pytest.fixture(scope="module")
def drawn() -> ByteSheet:
    return SpriteSheet.load_bytes(4)


@pytest.mark.parametrize("kind", PASSERS)
def test_everything_on_the_streets_stands_on_the_ground_and_reaches_no_further_than_it_says(
    kind: str,
) -> None:
    one = PASSERS[kind]
    scene = Scene()

    _built(one.build)(scene, one.looks - 1)

    ahead, _, up = np.array(scene.corners).T
    assert np.abs(ahead).max() <= one.ahead + 1e-6
    assert abs(up.min()) < 0.05


@pytest.mark.parametrize("kind", [kind for kind, one in PASSERS.items() if one.looks > 1])
def test_every_look_of_something_on_the_streets_is_a_picture_of_its_own(
    drawn: ByteSheet, kind: str
) -> None:
    names = [passer_name(kind, look, 1, 0) for look in range(PASSERS[kind].looks)]

    pictures = {drawn.pixels[drawn.names.index(name)].tobytes() for name in names}

    assert len(pictures) == len(names)
