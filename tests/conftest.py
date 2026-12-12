import fcntl
import os
import pickle
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor

import pytest
from PIL import Image

from builders import open_boards
from railroads.sim.tiles import activate

activate(open_boards())

SHEET_RESOLUTIONS = (1, 2, 3)


@pytest.fixture(autouse=True)
def flat_boards() -> Iterator[None]:
    """Every test begins on boards that make and want of every good its base amount, earn its base
    price and open every buyer, unless it makes a game or turns the boards itself."""
    activate(open_boards())
    yield
    activate(open_boards())


@pytest.fixture(scope="session")
def drawn_sheets(
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[int, tuple[Image.Image, dict[str, list[int]]]]:
    """The sprite sheet drawn from the art code at each of SHEET_RESOLUTIONS. Drawing its thousands
    of sprites takes long, so a test run draws it once, on every core: under xdist the first worker
    to need it draws it and leaves it in the run's temporary folder for the others."""
    if "PYTEST_XDIST_WORKER" not in os.environ:
        return _drawn_sheets()
    shared = tmp_path_factory.getbasetemp().parent / "drawn_sheets.pickle"
    with shared.with_suffix(".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if shared.exists():
            return pickle.loads(shared.read_bytes())
        sheets = _drawn_sheets()
        shared.write_bytes(pickle.dumps(sheets))
        return sheets


def _drawn_sheets() -> dict[int, tuple[Image.Image, dict[str, list[int]]]]:
    from railroads.ui.pixel.art.registry import draw_sheets

    with ProcessPoolExecutor() as pool:
        return draw_sheets(SHEET_RESOLUTIONS, mapped=pool.map)
