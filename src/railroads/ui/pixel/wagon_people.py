"""People seen through carriage windows (railroads.ui.pixel.wagons): passengers in their seats, and
diners at laid tables."""

from railroads.ui.pixel import train_parts as parts
from railroads.ui.pixel.models import RGB, Model

# People seen through the windows of a full coach: their faces, coats and hair or hats; and the
# dining car's tablecloths and table lamps.
FACES: tuple[RGB, ...] = ((232, 194, 160), (210, 160, 122), (176, 124, 88))
COATS: tuple[RGB, ...] = (
    (52, 58, 84),
    (112, 44, 40),
    (70, 74, 62),
    (128, 104, 70),
    (44, 42, 46),
    (150, 130, 158),
)
HAIR: tuple[RGB, ...] = ((40, 32, 28), (96, 64, 40), (150, 120, 80), (30, 30, 34))
TABLECLOTH: RGB = (240, 238, 230)
TABLE_LAMP: RGB = (250, 214, 130)


def passengers(
    m: Model, windows: list[tuple[tuple[float, float], tuple[float, float]]], wide: float = 0.08
) -> None:
    """People sitting at `windows` on both sides, `wide` out from the middle, seen through the
    glass: a head and shoulders in most of them, in coats of many colours, now and then a seat
    left empty."""
    with m.fine():
        for k, ((u0, u1), (z0, z1)) in enumerate(windows):
            if k % 5 == 3:
                continue
            width, height = u1 - u0, z1 - z0
            middle = u0 + width * (0.38, 0.5, 0.62)[k % 3]
            half = min(width * 0.3, 0.014)
            head = half * 0.55
            neck = z0 + height * 0.42
            coat = COATS[k * 5 % len(COATS)]
            face = FACES[k * 2 % len(FACES)]
            hair = HAIR[k * 3 % len(HAIR)]
            for v in (wide + 0.0018, -wide - 0.0018):
                parts.plate(m, (middle - half, middle + half), (z0 + 0.0005, neck), v, coat)
                parts.plate(
                    m, (middle - head, middle + head), (neck, neck + height * 0.27), v, face
                )
                parts.plate(
                    m,
                    (middle - head * 1.1, middle + head * 1.1),
                    (neck + height * 0.21, neck + height * 0.31),
                    v * 1.0002,
                    hair,
                )


def diners(
    m: Model, windows: list[tuple[tuple[float, float], tuple[float, float]]], wide: float = 0.08
) -> None:
    """Tables laid at a dining car's `windows` on both sides, `wide` out from the middle: a
    diner, a white tablecloth in front of them and a lamp lit on the table."""
    passengers(m, windows, wide)
    with m.fine():
        for (u0, u1), (z0, z1) in windows:
            middle, height = (u0 + u1) / 2, z1 - z0
            for v in (wide + 0.0019, -wide - 0.0019):
                parts.plate(m, (u0 + 0.002, u1 - 0.002), (z0, z0 + height * 0.22), v, TABLECLOTH)
                parts.plate(
                    m,
                    (middle - 0.0035, middle + 0.0035),
                    (z0 + height * 0.22, z0 + height * 0.42),
                    v * 1.0002,
                    TABLE_LAMP,
                )
