"""Who walks the streets of villages and towns, as lit models in metres
(railroads.ui.pixel.art.figures), dressed for their work and their day: the people of the 1850s,
of the 1880s, of the years round the first war, of the 1940s, the 1960s and the 1980s, and those
of today.

Each builds someone, or a few who go together, round their own middle facing along u, v running
to their right, at their true size, in the look asked for."""

import math

from railroads.ui.pixel.art.figures import (
    BACK,
    BENT,
    BLACK,
    CHIN,
    CLASPED,
    DENIM,
    FORTH,
    HANGING,
    HIP,
    LINKED,
    PUSHING,
    RAISED,
    SEAT_LOW,
    STRAW,
    Man,
    Woman,
    bag,
    basket,
    boards,
    cane,
    child,
    cup,
    darker,
    dressed,
    headphones,
    hoop,
    ladder_on,
    man,
    papers,
    parasol,
    phone,
    rolled_umbrella,
    sack_on,
    sheaf_on,
    tool,
    woman,
)
from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_animals import cow, dog, goose, hen, leash, sheep
from railroads.ui.pixel.art.street_parts import (
    egg,
    limb,
    loft,
    oval,
    panel,
    sheet,
    spoked,
    tyred,
)

# The 1850s and 60s.


def gentleman(s: Scene, look: int = 0) -> None:
    """A gentleman out walking in a frock coat and a top hat, with his cane."""
    coats = (
        (62, 74, 114),
        (134, 90, 58),
        (84, 106, 82),
        (122, 58, 64),
        (104, 90, 128),
        (76, 106, 114),
    )
    legs = (
        (172, 162, 144),
        (98, 90, 84),
        (184, 170, 140),
        (132, 130, 132),
        (190, 178, 156),
        (96, 94, 100),
    )
    fronts = (
        (190, 172, 120),
        (150, 54, 48),
        (214, 206, 186),
        (76, 102, 116),
        (206, 190, 120),
        (196, 96, 66),
    )
    k = look % len(coats)
    hands = man(
        s,
        Man(
            coats[k],
            legs[k],
            "top",
            skirts=0.46,
            flare=0.035,
            waistcoat=fronts[k],
            hair=("brown", "grey", "black", "red", "fair", "brown")[k],
            beard=k in (1, 2),
            right=BENT,
            left=BACK,
            stride=0.19,
        ),
    )
    cane(s, hands["right"])


def lady(s: Scene, look: int = 0) -> None:
    """A lady in a crinoline and a bonnet, under a parasol or wrapped in a shawl."""
    dresses = (
        (122, 146, 190),
        (186, 84, 92),
        (126, 150, 104),
        (206, 176, 112),
        (134, 96, 142),
        (88, 134, 136),
        (224, 158, 128),
        (96, 112, 166),
    )
    trims = (
        (228, 232, 238),
        (108, 34, 48),
        (230, 226, 202),
        (134, 78, 44),
        (226, 214, 232),
        (228, 216, 180),
        (248, 236, 222),
        (52, 62, 104),
    )
    k = look % len(dresses)
    shawled = k in (1, 3, 7)
    hands = woman(
        s,
        Woman(
            dresses[k],
            "crinoline",
            trims[k],
            "bonnet",
            (226, 206, 164) if k != 4 else (236, 230, 236),
            ribbon=darker(dresses[k]),
            hair=("fair", "black", "brown", "red", "brown", "black", "fair", "grey")[k],
            shawl={1: (206, 190, 160), 3: (96, 60, 60), 7: (232, 226, 210)}.get(k),
            right=RAISED if not shawled else CLASPED,
            left=CLASPED,
        ),
    )
    if not shawled:
        parasol(s, hands["right"], trims[k], dresses[k])


def couple(s: Scene, look: int = 0) -> None:
    """A gentleman with a lady on his arm."""
    with s.placed(0.0, 0.30):
        gentleman(s, look + 1)
    with s.placed(0.02, -0.46):
        lady(s, look * 3 + 1)


def farmer(s: Scene, look: int = 0) -> None:
    """A farmer in a smock and a straw hat, or in his waistcoat and a cap, with a rake, a fork, a
    scythe or a spade over his shoulder or a sheaf on it."""
    k = look % 5
    hands = man(
        s,
        Man(
            ((214, 202, 174), (104, 122, 142), (150, 110, 74), (96, 116, 84), (116, 78, 58))[k],
            ((98, 78, 58), (84, 84, 80), (70, 66, 64), (112, 92, 66), (92, 96, 108))[k],
            "straw" if k < 3 else "cap",
            (STRAW, STRAW, STRAW, (126, 104, 74), (88, 80, 74))[k],
            skirts=0.34 if k < 3 else 0.0,
            flare=0.03,
            sleeves=(None, None, None, (232, 224, 206), (224, 214, 192))[k],
            waistcoat=(226, 218, 200) if k > 2 else None,
            hair=("brown", "grey", "black", "red", "grey")[k],
            beard=k in (1, 4),
            shoes=(60, 44, 34),
            scarf=((168, 48, 42), None, (54, 84, 122), None, (186, 62, 48))[k],
            right=(0.20, 0.02, -0.10) if k != 3 else (0.10, -0.06, 0.22),
            left=FORTH,
            stride=0.22,
            stout=1.08,
        ),
    )
    if k == 3:
        sheaf_on(s)
    else:
        tool(s, hands["right"], ("rake", "fork", "scythe", "", "spade")[k])


def countrywoman(s: Scene, look: int = 0) -> None:
    """A woman of the village in an apron and a headscarf with a basket of eggs, apples or
    flowers, with firewood on her back or a rake over her shoulder."""
    k = look % 5
    hands = woman(
        s,
        Woman(
            ((132, 66, 58), (72, 92, 126), (102, 112, 70), (112, 92, 76), (190, 92, 78))[k],
            "plain",
            None,
            "scarf" if k != 4 else "straw",
            ((226, 196, 88), (222, 226, 226), (178, 56, 48), (206, 92, 70), STRAW)[k],
            ribbon=(70, 96, 140),
            hair="brown" if k != 4 else "fair",
            locks="plaits" if k == 4 else "bun",
            bodice=(
                (226, 214, 190),
                (150, 60, 56),
                (226, 218, 196),
                (94, 108, 88),
                (238, 230, 212),
            )[k],
            apron=(
                (230, 224, 206),
                (214, 208, 190),
                (196, 206, 214),
                (206, 196, 172),
                (224, 226, 230),
            )[k],
            right=((0.10, 0.10, -0.46), (0.10, 0.10, -0.46), (0.10, 0.10, -0.46), CLASPED, CARRIED)[
                k
            ],
            left=HIP if k != 3 else CLASPED,
            stride=0.14,
        ),
    )
    if k == 3:
        _firewood(s)
        return
    if k == 4:
        tool(s, hands["right"], "rake")
        return
    apple, petal = (188, 46, 38), (228, 196, 70)
    loads: tuple[tuple[RGB, ...], ...] = (
        ((240, 230, 208),) * 6,
        (apple, (204, 64, 40), (176, 50, 40), (206, 160, 60), apple, (182, 60, 44)),
        (petal, (210, 80, 96), (236, 232, 226), (150, 96, 170), petal, (210, 80, 96)),
    )
    basket(s, hands["right"], loads[k], 1.15)


CARRIED: Vec = (0.20, 0.02, -0.10)


def _firewood(s: Scene) -> None:
    """A bundle of sticks tied across someone's back."""
    with s.thin():
        for n in range(11):
            u, z = -0.20 - 0.075 * (n % 3), 1.06 + 0.10 * (n // 3) + 0.03 * (n % 2)
            v = 0.04 * ((n * 7) % 5 - 2)
            bark = Paint((140, 104, 72)).toned(0.88 + 0.07 * (n % 4))
            limb(s, ((u, v - 0.46, z), (u, v + 0.46, z + 0.03)), (0.032, 0.026), bark, 5, ends=True)
        for v in (-0.16, 0.16):
            s.bar((-0.10, v, 1.46), (-0.28, v, 1.42), 0.03, Paint((92, 70, 52)))
            s.bar((-0.10, v, 1.46), (0.13, v * 0.8, 1.30), 0.03, Paint((92, 70, 52)))


def wheelbarrow(s: Scene, look: int = 0) -> None:
    """Someone of the village wheeling a barrow of cabbages and pumpkins, or of turf."""
    k = look % 2
    grip: Vec = (0.30, -0.02, -0.52)
    with s.placed(-0.62):
        man(
            s,
            Man(
                ((166, 150, 118), (92, 88, 92))[k],
                ((104, 86, 66), (86, 92, 104))[k],
                ("straw", "cap")[k],
                (STRAW, (110, 92, 72))[k],
                sleeves=((228, 220, 202), (178, 78, 62))[k],
                waistcoat=(226, 218, 200) if k else None,
                hair=("grey", "brown")[k],
                beard=k == 0,
                shoes=(62, 46, 36),
                right=grip,
                left=grip,
                stride=0.22,
            ),
        )
    wood = Paint(((92, 132, 104), (164, 122, 80))[k])
    with s.thin():
        for side in (-1.0, 1.0):
            s.bar((-0.36, side * 0.20, 0.88), (0.92, side * 0.10, 0.34), 0.045, wood)
            s.bar((0.02, side * 0.19, 0.66), (0.0, side * 0.22, 0.02), 0.04, wood)
    spoked(s, (0.92, 0.0, 0.24), 0.24, Paint((176, 134, 86)), 8, wide=0.06)
    tray = [
        [(u, half * 1.2, high), (u, half, low), (u, -half, low), (u, -half * 1.2, high)]
        for u, half, low, high in ((-0.06, 0.20, 0.66, 0.90), (0.66, 0.17, 0.44, 0.78))
    ]
    loft(s, tray, wood, closed=False)
    for end, way in ((tray[0], -1), (tray[1], 1)):
        panel(s, end, wood, (way, 0, 0.2))
    heap: tuple[RGB, ...] = (
        ((122, 168, 92), (226, 136, 48), (142, 182, 104), (232, 150, 60)),
        ((96, 72, 54), (112, 84, 60), (86, 64, 50), (104, 78, 58)),
    )[k]
    for n in range(11):
        u, v = 0.04 + 0.17 * (n % 4), -0.13 + 0.13 * (n // 4)
        spot: Vec = (u, v, 0.92 - 0.14 * (n % 4) / 3 + 0.05 * (n % 3))
        egg(s, spot, (0.11, 0.10, 0.09), Paint(heap[(n * 3) % 4]), 7, 4)


def mother_and_child(s: Scene, look: int = 0) -> None:
    """A woman of the village with a child by the hand."""
    k = look % 2
    with s.placed(0.0, 0.24):
        woman(
            s,
            Woman(
                ((84, 118, 108), (164, 84, 72))[k],
                "plain",
                None,
                ("scarf", "bonnet")[k],
                ((236, 226, 200), (226, 206, 164))[k],
                ribbon=(120, 56, 52),
                hair=("black", "brown")[k],
                shawl=((176, 74, 60), (112, 128, 150))[k],
                apron=(228, 220, 202),
                right=(0.06, 0.05, -0.52),
                left=(0.04, 0.12, -0.46),
                stride=0.12,
            ),
        )
    with s.placed(0.04, -0.36):

        def build(inner: Scene) -> None:
            if k:
                man(
                    inner,
                    Man(
                        (92, 112, 148),
                        (112, 96, 76),
                        "cap",
                        (104, 92, 78),
                        shorts=True,
                        socks=(206, 196, 176),
                        hair="red",
                        right=(0.0, 0.10, 0.20),
                        left=FORTH,
                        stride=0.22,
                    ),
                )
            else:
                woman(
                    inner,
                    Woman(
                        (214, 150, 92),
                        "flared",
                        hair="fair",
                        locks="plaits",
                        apron=(238, 232, 218),
                        stockings=(232, 226, 212),
                        right=(0.0, 0.10, 0.20),
                        left=(0.16, 0.04, -0.40),
                        stride=0.16,
                    ),
                )

        child(s, build, 0.60)


def hens(s: Scene, look: int = 0) -> None:
    """Hens scratching about at the roadside and the cock who watches over them."""
    k = look % 2
    colours: tuple[RGB, ...] = ((240, 234, 220), (176, 106, 62), (240, 234, 220), (112, 78, 60))
    for n, (u, v, turn, down) in enumerate(
        (
            (-0.52, 0.18, 20, True),
            (-0.10, -0.26, 160, False),
            (0.12, 0.30, -50, True),
            (0.50, -0.06, 75, True),
            (0.86, 0.28, 10, False),
        )
    ):
        with s.placed(u, v, turn=turn + 40 * k):
            hen(s, colours[(n + k) % 4], down)
    with s.placed(-0.92, -0.18, turn=30 + 90 * k, scale=1.25):
        hen(s, (186, 92, 48), False, cock=True)


def workman(s: Scene, look: int = 0) -> None:
    """A workman in his shirt sleeves and a cap, a sack on his shoulder or his hands free."""
    k = look % 3
    man(
        s,
        Man(
            ((104, 74, 54), (70, 84, 104), (118, 108, 82))[k],
            ((86, 80, 74), (104, 88, 66), (62, 62, 68))[k],
            "cap",
            ((92, 88, 84), (70, 58, 48), (104, 92, 66))[k],
            sleeves=((226, 218, 200), (206, 196, 176), (182, 70, 60))[k],
            apron=(176, 150, 112) if k == 1 else None,
            waistcoat=(226, 218, 200) if k != 1 else None,
            scarf=(172, 48, 42) if k == 0 else None,
            right=(0.10, -0.06, 0.22) if k == 0 else FORTH,
            left=BACK if k else HIP,
            stride=0.22,
            stout=1.05,
        ),
    )
    if k == 0:
        sack_on(s)


def boy(s: Scene, look: int = 0) -> None:
    """A boy in a cap bowling a hoop along."""
    k = look % 2

    def build(inner: Scene) -> None:
        man(
            inner,
            Man(
                ((70, 92, 130), (150, 62, 52))[k],
                (92, 84, 78),
                "cap",
                (84, 76, 72),
                hair=("fair", "red")[k],
                right=BENT,
                left=BACK,
                stride=0.27,
            ),
        )

    child(s, build, 0.74)
    hoop(s)


def girl(s: Scene, look: int = 0) -> None:
    """A girl in a pinafore and a straw hat."""
    k = look % 2

    def build(inner: Scene) -> None:
        woman(
            inner,
            Woman(
                ((206, 112, 120), (112, 142, 188))[k],
                "full",
                (240, 236, 226),
                "straw",
                STRAW,
                ribbon=((178, 48, 60), (48, 76, 138))[k],
                hair=("fair", "brown")[k],
                locks="plaits",
                apron=(240, 236, 226),
                stockings=(236, 230, 220),
                right=HANGING,
                left=FORTH,
            ),
        )

    child(s, build, 0.72)


def constable(s: Scene, _look: int = 0) -> None:
    """A policeman on his beat, in a helmet and a buttoned blue coat."""
    man(
        s,
        Man(
            (50, 64, 108),
            (50, 58, 88),
            "helmet",
            (42, 52, 84),
            skirts=0.22,
            flare=0.015,
            hair="brown",
            beard=True,
            belt=(26, 26, 30),
            right=BACK,
            left=HIP,
            stride=0.16,
            stout=1.1,
        ),
    )


def coachman(s: Scene, look: int = 0) -> None:
    """A coachman on his box in a caped greatcoat, the reins and a whip in his hands."""
    k = look % 4
    hands = man(
        s,
        Man(
            ((66, 82, 130), (146, 106, 70), (80, 102, 78), (122, 54, 60))[k],
            (64, 58, 58),
            "top",
            hat_colour=(48, 46, 54) if k != 1 else (116, 106, 96),
            skirts=0.4,
            cape=((78, 96, 148), (164, 122, 84), (94, 118, 90), (140, 64, 68))[k],
            hair=("brown", "grey", "red", "black")[k],
            beard=k in (1, 3),
            right=(0.30, -0.02, -0.26),
            left=(0.34, -0.08, -0.32),
            seated=True,
        ),
    )
    u, v, z = hands["right"]
    z -= SEAT_LOW
    s.bar((u, v, z), (u + 0.34, v + 0.10, z + 1.15), 0.016, Paint((86, 60, 42)))


def fare(s: Scene, look: int = 0) -> None:
    """A gentleman riding."""
    k = look % 3
    man(
        s,
        Man(
            ((86, 92, 118), (136, 92, 62), (82, 98, 82))[k],
            ((150, 142, 128), (88, 80, 76), (166, 154, 128))[k],
            "top",
            waistcoat=((200, 184, 134), (150, 54, 48), (214, 206, 186))[k],
            skirts=0.4,
            hair=("brown", "grey", "black")[k],
            beard=k == 1,
            right=(0.30, -0.04, -0.36),
            left=(0.30, -0.04, -0.38),
            seated=True,
        ),
    )


def lady_riding(s: Scene, look: int = 0, shaded: bool = True) -> None:
    """A lady riding under her parasol."""
    k = look % 4
    dress = ((206, 118, 134), (130, 152, 192), (226, 202, 150), (146, 168, 122))[k]
    trim = ((246, 232, 232), (236, 238, 244), (132, 80, 48), (238, 236, 216))[k]
    hands = woman(
        s,
        Woman(
            dress,
            "crinoline",
            None,
            "bonnet" if k % 2 else "wide",
            (232, 214, 172),
            ribbon=darker(dress),
            hair=("fair", "brown", "red", "black")[k],
            right=RAISED if shaded else CLASPED,
            left=CLASPED,
            seated=True,
        ),
    )
    if shaded:
        with s.placed(0.0, 0.0, -SEAT_LOW):
            parasol(s, hands["right"], trim, dress, 0.46)


def goose_girl(s: Scene, look: int = 0) -> None:
    """A girl driving the village's geese along with a switch."""
    k = look % 2
    with s.placed(-0.95, 0.15):

        def build(inner: Scene) -> None:
            hands = woman(
                inner,
                Woman(
                    ((176, 70, 62), (80, 108, 152))[k],
                    "plain",
                    None,
                    "scarf",
                    ((238, 226, 196), (206, 84, 70))[k],
                    hair="fair",
                    bodice=(238, 232, 218),
                    apron=(226, 218, 198),
                    right=(0.34, 0.08, -0.12),
                    left=BACK,
                    stride=0.16,
                ),
            )
            u, v, z = hands["right"]
            inner.bar((u, v, z), (u + 0.62, v, z + 0.42), 0.02, Paint((150, 112, 70)))

        child(s, build, 0.86)
    for u, v, turn, down in (
        (0.10, 0.42, 8, False),
        (0.30, -0.22, -12, True),
        (0.72, 0.14, 4, False),
        (1.10, -0.14, 14, False),
        (1.02, 0.50, -6, True),
    ):
        with s.placed(u, v):
            goose(s, turn, down)


def shepherd(s: Scene, look: int = 0) -> None:
    """A shepherd and his dog behind a few of the flock, one of them black."""
    k = look % 2
    with s.placed(-1.55, 0.30):
        hands = man(
            s,
            Man(
                ((148, 118, 84), (96, 104, 88))[k],
                (94, 82, 66),
                "straw" if k == 0 else "cap",
                (STRAW, (96, 84, 68))[k],
                skirts=0.42,
                flare=0.05,
                hair=("grey", "brown")[k],
                beard=k == 0,
                scarf=(None, (170, 54, 44))[k],
                shoes=(70, 52, 40),
                right=(0.26, 0.10, -0.14),
                left=BACK,
                stride=0.18,
            ),
        )
        u, v, _ = hands["right"]
        crook = Paint((150, 112, 72))
        bow = [math.radians(d) for d in range(0, 241, 40)]
        hook = [(u + 0.06 + 0.10 * math.cos(a), v, 1.92 + 0.10 * math.sin(a)) for a in bow]
        with s.thin():
            limb(s, [(u + 0.04, v, 0.0), *hook], [0.018] * 8, crook, 5)
    with s.placed(-1.05, -0.55, turn=6):
        dog(s, "collie")
    for n, (u, v, turn, grazing) in enumerate(
        (
            (-0.32, 0.42, 5, False),
            (-0.12, -0.26, -8, True),
            (0.62, 0.10, 3, False),
            (1.22, 0.58, 10, True),
            (1.40, -0.28, -4, False),
        )
    ):
        with s.placed(u, v):
            sheep(s, turn, n == 1 + k * 2, grazing)


def cowherd(s: Scene, look: int = 0) -> None:
    """Someone leading a cow along on a rope."""
    k = look % 3
    with s.placed(-0.55, 0.10):
        cow(s, k)
    with s.placed(1.25, -0.35):
        hold: Vec = (-0.12, 0.08, -0.40)
        if k == 1:
            hands = woman(
                s,
                Woman(
                    (84, 106, 146),
                    "plain",
                    None,
                    "scarf",
                    (196, 66, 54),
                    bodice=(230, 222, 204),
                    apron=(224, 216, 196),
                    right=hold,
                    left=FORTH,
                    stride=0.15,
                ),
            )
        else:
            hands = man(
                s,
                Man(
                    ((206, 192, 160), (0, 0, 0), (104, 88, 70))[k],
                    (90, 80, 66),
                    ("straw", "", "cap")[k],
                    (STRAW, BLACK, (90, 82, 72))[k],
                    sleeves=(226, 218, 202),
                    skirts=0.2,
                    right=hold,
                    left=FORTH,
                    stride=0.18,
                ),
            )
    u, v, z = hands["right"]
    with s.thin():
        rope = ((u + 1.25, v - 0.35, z), (1.02, 0.0, 0.86), (0.74, 0.08, 1.16))
        limb(s, rope, (0.014,) * 3, Paint((196, 170, 120)), 4)


def milkmaid(s: Scene, look: int = 0) -> None:
    """A milkmaid with two pails on a yoke over her shoulders."""
    k = look % 2
    woman(
        s,
        Woman(
            ((92, 122, 164), (168, 76, 70))[k],
            "plain",
            None,
            "scarf" if k else "straw",
            ((0, 0, 0), (236, 228, 206))[k] if k else STRAW,
            ribbon=(52, 76, 130),
            hair="fair",
            bodice=(238, 232, 218),
            apron=(236, 230, 214),
            right=(0.04, 0.26, -0.30),
            left=(0.04, 0.26, -0.30),
            stride=0.14,
        ),
    )
    wood, tin = Paint((176, 130, 80)), Paint((196, 198, 200))
    with s.thin():
        limb(
            s,
            ((-0.05, -0.66, 1.42), (-0.06, -0.25, 1.50), (-0.06, 0.25, 1.50), (-0.05, 0.66, 1.42)),
            (0.03, 0.045, 0.045, 0.03),
            wood,
            6,
            ends=True,
        )
        for side in (-0.64, 0.64):
            s.bar((-0.05, side, 1.42), (-0.05, side, 0.74), 0.014, Paint((120, 112, 104)))
            milk = Paint((246, 244, 236))
            pail = (0.0, side)
            s.lathe([(0.34, 0.135), (0.66, 0.165)], tin if k else wood, None, pail, 10)
            s.lathe([(0.62, 0.155), (0.63, 0.15)], milk, milk, pail, 10)
            rim = [math.pi * n / 6 for n in range(7)]
            bow = [(0.16 * math.cos(a), side, 0.66 + 0.16 * math.sin(a)) for a in rim]
            limb(s, bow, [0.012] * 7, Paint((120, 112, 104)), 4)


def lamplighter(s: Scene, _look: int = 0) -> None:
    """The lamplighter on his round, his ladder on his shoulder and his lit pole in his hand."""
    hands = man(
        s,
        Man(
            (112, 92, 74),
            (84, 80, 84),
            "cap",
            (72, 66, 66),
            skirts=0.18,
            scarf=(188, 60, 48),
            hair="grey",
            beard=True,
            right=(0.16, 0.10, 0.06),
            left=(0.26, 0.04, -0.30),
            stride=0.2,
        ),
    )
    ladder_on(s)
    u, v, z = hands["left"]
    with s.thin():
        s.bar((u, v, z - 0.5), (u + 0.12, v, z + 1.35), 0.024, Paint((150, 110, 70)))
        egg(s, (u + 0.12, v, z + 1.42), (0.05, 0.05, 0.08), Paint((255, 206, 96)), 7, 5)


def sweep(s: Scene, _look: int = 0) -> None:
    """A chimney sweep, black from head to foot, his round brush over his shoulder."""
    soot: RGB = (66, 62, 64)
    hands = man(
        s,
        Man(
            soot,
            (58, 54, 56),
            "top",
            (52, 48, 50),
            skin=2,
            hair="black",
            skirts=0.2,
            scarf=(176, 60, 50),
            right=(0.20, 0.02, -0.10),
            left=FORTH,
            stride=0.21,
        ),
    )
    tool(s, hands["right"], "brush")
    u, v, z = hands["left"]
    with s.thin():
        for k in range(10):
            a = 2 * math.pi * k / 10
            coil = (u + 0.17 * math.cos(a), v, z - 0.16 + 0.17 * math.sin(a))
            turn = 2 * math.pi * (k + 1) / 10
            after = (u + 0.17 * math.cos(turn), v, z - 0.16 + 0.17 * math.sin(turn))
            s.bar(coil, after, 0.035, Paint((150, 124, 88)))


# The 1870s to the end of the century.


def stroller(s: Scene, look: int = 0) -> None:
    """A man about town of the 1880s: in a bowler, a striped blazer and a boater, a long coat with
    a collar of fur or a grey morning coat."""
    k, who = dressed(
        look,
        (
            Man(
                (142, 104, 70),
                (134, 98, 68),
                "bowler",
                (84, 62, 50),
                waistcoat=(206, 178, 122),
                skirts=0.14,
                hair="brown",
                right=BENT,
                left=BACK,
            ),
            Man(
                (232, 224, 204),
                (226, 220, 204),
                "boater",
                STRAW,
                scarf=(52, 74, 132),
                skirts=0.16,
                flare=0.01,
                hair="fair",
                shoes=(232, 228, 216),
                right=BENT,
                left=BACK,
            ),
            Man(
                (72, 92, 82),
                (74, 72, 76),
                "top",
                skirts=0.56,
                flare=0.02,
                collar=(120, 86, 60),
                hair="grey",
                beard=True,
                right=BENT,
                left=BACK,
            ),
            Man(
                (150, 152, 158),
                (98, 98, 108),
                "bowler",
                (134, 136, 142),
                waistcoat=(232, 226, 210),
                skirts=0.40,
                flare=0.01,
                hair="black",
                right=BENT,
                left=BACK,
            ),
        ),
        (
            (
                0,
                {
                    "coat": (98, 108, 90),
                    "trousers": (94, 100, 86),
                    "hat_colour": (72, 72, 62),
                    "waistcoat": (186, 92, 72),
                },
            ),
            (
                2,
                {
                    "coat": (112, 80, 98),
                    "trousers": (84, 80, 84),
                    "collar": (206, 196, 180),
                    "hair": "red",
                },
            ),
        ),
    )
    hands = man(s, who)
    if k == 1:
        navy = Paint((52, 74, 132))
        with s.thin():
            for side in (-1.0, 1.0):
                for v in (0.07, 0.145):
                    s.bar((0.142, side * v, 0.94), (0.134, side * v, 1.36), 0.022, navy)
                    s.bar((-0.142, side * v, 0.94), (-0.130, side * v, 1.36), 0.022, navy)
    if k == 3:
        rolled_umbrella(s, hands["right"])
    else:
        cane(s, hands["right"])


# The ladies of the 1880s: their dress, its trimming, their hat and its ribbon, their hair and
# whether they carry a parasol; and of the 1890s: skirt, trimming, bodice, hat and its colour and
# ribbon, and their hair.
BUSTLES: tuple[tuple[RGB, RGB, RGB, RGB, str, bool], ...] = (
    ((142, 76, 118), (226, 190, 120), (108, 56, 88), (236, 202, 130), "brown", False),
    ((70, 130, 132), (236, 228, 204), (232, 218, 180), (84, 148, 148), "fair", True),
    ((198, 112, 64), (112, 52, 40), (120, 60, 42), (236, 190, 120), "black", False),
    ((96, 112, 160), (222, 226, 236), (64, 76, 118), (206, 84, 80), "red", False),
    ((206, 140, 152), (124, 52, 72), (240, 226, 214), (168, 70, 92), "brown", True),
)
BELLS: tuple[tuple[RGB, RGB | None, RGB, str, RGB, RGB, str], ...] = (
    ((62, 78, 122), None, (242, 238, 228), "boater", STRAW, (176, 46, 48), "red"),
    (
        (88, 124, 86),
        (232, 220, 184),
        (88, 124, 86),
        "wide",
        (222, 206, 168),
        (168, 62, 76),
        "brown",
    ),
    ((122, 88, 70), None, (206, 152, 96), "boater", STRAW, (70, 92, 74), "fair"),
)


def belle(s: Scene, look: int = 0) -> None:
    """A lady of the 1880s with a bustle, or of the 1890s in a bell skirt and sleeves as full as
    balloons."""
    k = look % (len(BUSTLES) + len(BELLS))
    if k < len(BUSTLES):
        dress, trim, felt, ribbon, hair, shaded = BUSTLES[k]
        hands = woman(
            s,
            Woman(
                dress,
                "bustle",
                trim,
                "wide",
                felt,
                ribbon=ribbon,
                hair=hair,
                right=RAISED if shaded else CLASPED,
                left=CLASPED,
                stride=0.14,
            ),
        )
        if shaded:
            parasol(s, hands["right"], trim, dress, 0.44)
        return
    skirt, band, bodice, hat, felt, ribbon, hair = BELLS[k - len(BUSTLES)]
    hands = woman(
        s,
        Woman(
            skirt,
            "bell",
            band,
            hat,
            felt,
            ribbon=ribbon,
            hair=hair,
            bodice=bodice,
            puffed=0.062,
            belt=darker(ribbon, 0.75) if band is None else None,
            right=(0.14, 0.06, -0.48),
            left=HIP,
            stride=0.16,
        ),
    )
    if band is not None:
        rolled_umbrella(s, hands["right"], (142, 70, 78))


def newsboy(s: Scene, look: int = 0) -> None:
    """A boy crying the papers, a sheet held up and the rest under his arm."""
    k = look % 2
    held: list[Vec] = []

    def build(inner: Scene) -> None:
        hands = man(
            inner,
            Man(
                ((124, 96, 70), (92, 104, 122))[k],
                ((96, 84, 72), (110, 92, 72))[k],
                "cap",
                ((128, 104, 78), (88, 86, 92))[k],
                shorts=True,
                socks=((92, 88, 86), (150, 64, 54))[k],
                scarf=((186, 58, 48), None)[k],
                hair=("fair", "red")[k],
                right=(0.14, 0.14, 0.40),
                left=(0.12, 0.06, -0.30),
                stride=0.2,
            ),
        )
        papers(inner, hands["left"])
        held.append(hands["right"])

    child(s, build, 0.80)
    u, v, z = (x * 0.80 for x in held[0])
    page = Paint((240, 236, 224))
    corners = [(u, v - 0.16, z), (u, v + 0.16, z), (u, v + 0.16, z + 0.40), (u, v - 0.16, z + 0.40)]
    with s.thin():
        sheet(s, corners, page)
        for side in (-0.004, 0.004):
            for k_line, up in enumerate((0.31, 0.22, 0.16, 0.10)):
                thick = 0.06 if k_line == 0 else 0.022
                line = [(u + side, v - 0.13, z + up), (u + side, v + 0.13, z + up)]
                top = [(u + side, v + 0.13, z + up + thick), (u + side, v - 0.13, z + up + thick)]
                s.face([*line, *top], Paint((92, 88, 86)), (side, 0, 0))


def sandwich_man(s: Scene, look: int = 0) -> None:
    """A man walking the pavement between two boards."""
    k = look % 3
    man(
        s,
        Man(
            ((98, 84, 72), (86, 88, 100), (112, 92, 66))[k],
            (82, 76, 74),
            ("bowler", "cap", "bowler")[k],
            ((70, 60, 56), (92, 84, 76), (56, 54, 58))[k],
            hair=("grey", "brown", "black")[k],
            beard=k == 0,
            skirts=0.2,
            right=HANGING,
            left=HANGING,
            stride=0.17,
        ),
    )
    word, paint, ink = (
        ("TEA", (238, 228, 200), (42, 92, 74)),
        ("SOAP", (226, 190, 84), (150, 40, 38)),
        ("COCOA", (140, 46, 42), (244, 222, 166)),
    )[k]
    boards(s, word, paint, ink)


def postman(s: Scene, look: int = 0) -> None:
    """The postman on his round, in blue with red piping, his bag at his side."""
    k = look % 2
    hands = man(
        s,
        Man(
            ((56, 72, 116), (70, 82, 106))[k],
            ((52, 64, 100), (64, 72, 92))[k],
            ("kepi", "peaked")[k],
            ((52, 66, 108), (66, 78, 102))[k],
            skirts=0.18,
            flare=0.01,
            belt=(186, 48, 44) if k == 0 else (46, 40, 40),
            hair=("grey", "brown")[k],
            beard=k == 0,
            right=(0.28, 0.0, -0.20),
            left=BACK,
            stride=0.22,
        ),
    )
    leather = Paint((166, 116, 70))
    with s.thin():
        s.box((-0.20, 0.16), (-0.33, -0.20), (0.76, 1.04), leather)
        s.box((-0.21, 0.17), (-0.335, -0.195), (0.93, 1.05), leather.toned(0.82))
        s.bar((-0.05, -0.20, 1.04), (0.0, 0.14, 1.48), 0.04, leather.toned(0.8))
        u, v, z = hands["right"]
        s.box((u - 0.04, u + 0.16), (v - 0.10, v + 0.06), (z, z + 0.03), Paint((244, 240, 228)))


def nursemaid(s: Scene, look: int = 0) -> None:
    """A nursemaid in her white apron and cap with a baby carriage on high wheels."""
    k = look % 2
    with s.placed(-0.50):
        woman(
            s,
            Woman(
                ((62, 70, 98), (98, 112, 146))[k],
                "bell",
                None,
                "cup",
                (244, 242, 236),
                hair="brown",
                apron=(242, 238, 228),
                collar=(242, 238, 228),
                right=PUSHING,
                left=PUSHING,
                stride=0.16,
            ),
        )
    body, lining = Paint(((122, 48, 48), (52, 84, 70))[k]), Paint((226, 206, 172))
    metal = Paint((62, 60, 64))
    with s.placed(0.44), s.thin():
        for u, r in ((-0.24, 0.32), (0.34, 0.24)):
            for side in (-0.25, 0.25):
                turns = [2 * math.pi * n / 14 for n in range(15)]
                rim = [(u + r * math.cos(a), side, r + r * math.sin(a)) for a in turns]
                limb(s, rim, [0.016] * 15, metal, 4)
                for spot in rim[:-1:2]:
                    s.bar((u, side, r), spot, 0.012, metal)
        tub = [(0.50, 0.02, 0.20, 0.14), (0.62, 0.02, 0.38, 0.20), (0.80, 0.02, 0.46, 0.22)]
        oval(s, tub, body, 12, (body, lining))
        for side in (-0.22, 0.22):
            s.bar((-0.36, side, 0.80), (-0.64, side, 1.02), 0.02, metal)
        s.bar((-0.64, -0.22, 1.02), (-0.64, 0.22, 1.02), 0.035, Paint((150, 110, 72)))
        _pram_hood(s, Paint((70, 60, 58)), 0.22, 0.80, 0.32)
        egg(s, (0.02, 0.0, 0.84), (0.22, 0.13, 0.06), Paint((244, 236, 226)), 8, 4)


def _pram_hood(s: Scene, cloth: Paint, half: float, low: float, far: float) -> None:
    """The raised hood over the head of a pram, on its ribs."""
    ribs = []
    for a in (math.radians(d) for d in (8, 40, 72, 104)):
        u, z = 0.18 + far * math.cos(a), low + far * math.sin(a)
        ribs.append(
            [(u, side * half, z + 0.05 * (1 - abs(side))) for side in (-1.0, -0.55, 0.0, 0.55, 1.0)]
        )
    loft(s, ribs, cloth.toned(1.1), closed=False)
    for side in (-1.0, 1.0):
        gore = [(rib[-1][0], side * half, rib[-1][2]) for rib in ribs]
        sheet(s, [(0.18, side * half, low), *gore], cloth)


def nuns(s: Scene, _look: int = 0) -> None:
    """Two nuns side by side."""
    for u, v, way in ((0.05, 0.30, 1.0), (-0.05, -0.30, -1.0)):
        with s.placed(u, v):
            woman(
                s,
                Woman(
                    (70, 68, 78),
                    "plain",
                    hat="veil",
                    hat_colour=(62, 60, 70),
                    right=CLASPED,
                    left=CLASPED if way > 0 else (0.16, -0.08, -0.34),
                    stride=0.13 * way,
                ),
            )


# From the turn of the century to the early 1930s.


def edwardian(s: Scene, look: int = 0) -> None:
    """A lady of the years before the first war under a hat as wide as her shoulders."""
    k, who = dressed(
        look,
        (
            Woman(
                (238, 230, 212),
                "bell",
                (212, 186, 146),
                "wide",
                (236, 224, 196),
                ribbon=(214, 132, 148),
                hair="brown",
                belt=(148, 176, 170),
                right=RAISED,
                left=CLASPED,
            ),
            Woman(
                (170, 148, 196),
                "bell",
                (236, 230, 240),
                "wide",
                (112, 86, 136),
                ribbon=(232, 214, 236),
                hair="black",
                right=HANGING,
                left=HIP,
                stride=0.15,
            ),
            Woman(
                (82, 100, 138),
                "bell",
                None,
                "wide",
                (72, 84, 118),
                ribbon=(210, 72, 66),
                hair="fair",
                bodice=(82, 100, 138),
                jacket=0.22,
                collar=(236, 230, 216),
                right=(0.14, 0.06, -0.48),
                left=FORTH,
                stride=0.16,
            ),
            Woman(
                (158, 74, 66),
                "bell",
                (98, 44, 44),
                "wide",
                (98, 44, 44),
                ribbon=(240, 214, 160),
                hair="red",
                collar=(112, 84, 64),
                right=CLASPED,
                left=CLASPED,
            ),
        ),
        (
            (
                1,
                {
                    "dress": (206, 164, 174),
                    "trim": (244, 238, 238),
                    "hat_colour": (238, 228, 214),
                    "ribbon": (178, 92, 112),
                    "hair": "fair",
                },
            ),
            (
                3,
                {
                    "dress": (94, 126, 108),
                    "trim": (60, 84, 70),
                    "hat_colour": (60, 84, 70),
                    "ribbon": (232, 206, 140),
                    "hair": "black",
                    "collar": (206, 196, 180),
                },
            ),
        ),
    )
    hands = woman(s, who)
    if k == 0:
        parasol(s, hands["right"], (244, 238, 222), (222, 160, 168), 0.46)
    elif k == 2:
        rolled_umbrella(s, hands["right"], (60, 64, 88))


def flapper(s: Scene, look: int = 0) -> None:
    """A woman of the 1920s in a straight coat or frock down to the knee and a cloche."""
    k = look % 6
    hands = woman(
        s,
        Woman(
            (
                (196, 74, 66),
                (92, 138, 142),
                (226, 200, 150),
                (116, 96, 134),
                (232, 176, 176),
                (70, 84, 128),
            )[k],
            "straight",
            ((118, 42, 42), None, (166, 110, 66), None, (246, 234, 226), None)[k],
            "cloche",
            (
                (118, 42, 42),
                (226, 214, 186),
                (166, 110, 66),
                (92, 72, 108),
                (238, 226, 214),
                (58, 70, 108),
            )[k],
            ribbon=(
                (240, 222, 190),
                (70, 104, 110),
                (236, 222, 190),
                (222, 206, 228),
                (196, 108, 118),
                (206, 84, 72),
            )[k],
            hair=("black", "fair", "brown", "red", "black", "fair")[k],
            locks="bob",
            collar=(None, (150, 112, 78), None, (206, 196, 184), None, (168, 164, 160))[k],
            stockings=(228, 198, 168),
            shoes=(
                (118, 42, 42),
                (64, 52, 48),
                (150, 100, 62),
                (62, 52, 64),
                (206, 150, 150),
                (48, 46, 56),
            )[k],
            right=(0.08, 0.10, -0.50),
            left=((0.16, 0.02, -0.36), CLASPED, FORTH, CLASPED, HIP, CLASPED)[k],
            stride=0.14,
        ),
    )
    if k in (0, 2, 4):
        bag(
            s,
            hands["right"],
            ((60, 44, 44), (112, 66, 44), (214, 120, 130))[k // 2],
            (0.20, 0.06, 0.14),
        )


def dandy(s: Scene, look: int = 0) -> None:
    """A man of the 1910s and 20s: in tweeds and a flat cap, a light suit and a boater, an overcoat
    and a soft hat, or his waistcoat with his dinner in a tin."""
    k, who = dressed(
        look,
        (
            Man(
                (158, 130, 92),
                (150, 124, 88),
                "cap",
                (150, 124, 88),
                shorts=True,
                socks=(110, 124, 96),
                shoes=(112, 74, 48),
                skirts=0.16,
                flare=0.01,
                hair="fair",
                right=BENT,
                left=BACK,
            ),
            Man(
                (222, 208, 178),
                (222, 210, 184),
                "boater",
                STRAW,
                waistcoat=(240, 236, 226),
                skirts=0.15,
                flare=0.008,
                hair="black",
                shoes=(146, 96, 60),
                right=(0.08, 0.06, -0.40),
                left=FORTH,
            ),
            Man(
                (90, 102, 124),
                (80, 78, 84),
                "fedora",
                (96, 104, 120),
                skirts=0.52,
                flare=0.02,
                hair="brown",
                scarf=(224, 216, 196),
                right=HANGING,
                left=FORTH,
            ),
            Man(
                (86, 80, 78),
                (104, 98, 92),
                "cap",
                (84, 78, 74),
                sleeves=(226, 220, 206),
                waistcoat=(226, 220, 206),
                scarf=(176, 56, 48),
                hair="red",
                right=HANGING,
                left=FORTH,
                stride=0.22,
            ),
            Man(
                (124, 84, 66),
                (94, 84, 80),
                "bowler",
                (70, 58, 54),
                skirts=0.48,
                flare=0.02,
                collar=(84, 66, 54),
                hair="grey",
                beard=True,
                right=BENT,
                left=BACK,
            ),
        ),
        (
            (
                1,
                {
                    "coat": (186, 200, 206),
                    "trousers": (182, 196, 202),
                    "waistcoat": (236, 220, 190),
                    "hair": "brown",
                },
            ),
            (
                2,
                {
                    "coat": (158, 128, 86),
                    "trousers": (86, 82, 82),
                    "hat_colour": (112, 92, 70),
                    "scarf": (130, 46, 46),
                    "hair": "red",
                },
            ),
        ),
    )
    hands = man(s, who)
    if k in (0, 4):
        cane(s, hands["right"])
    elif k == 2:
        papers(s, (hands["right"][0] + 0.04, hands["right"][1], hands["right"][2] + 0.06), 0.24)
    elif k == 3:
        bag(s, hands["right"], (206, 208, 210), (0.18, 0.12, 0.16))


def sailor_suit(s: Scene, look: int = 0) -> None:
    """A child of the 1900s to 20s in a sailor suit or a white frock with a big bow."""
    k = look % 3

    def build(inner: Scene) -> None:
        if k == 1:
            woman(
                inner,
                Woman(
                    (244, 238, 226),
                    "flared",
                    (214, 122, 140),
                    hair="fair",
                    locks="long",
                    belt=(214, 122, 140),
                    stockings=(60, 56, 62),
                    right=(0.24, 0.16, -0.20),
                    left=(0.24, 0.16, -0.20),
                    stride=0.18,
                ),
            )
            bow = Paint((214, 122, 140))
            for side in (-1.0, 1.0):
                egg(inner, (-0.06, side * 0.09, 1.79), (0.04, 0.08, 0.05), bow, 7, 4)
            return
        navy: RGB = (62, 82, 132)
        man(
            inner,
            Man(
                ((240, 236, 224), (0, 0, 0), navy)[k],
                ((240, 236, 224), (0, 0, 0), (236, 230, 214))[k],
                ("straw", "", "beret")[k],
                (STRAW, BLACK, navy)[k],
                collar=((62, 82, 132), None, (236, 232, 222))[k],
                shorts=True,
                socks=((62, 62, 72), None, (236, 232, 222))[k],
                hair=("brown", "fair", "fair")[k],
                right=(0.34, 0.06, -0.30),
                left=BACK,
                stride=0.24,
            ),
        )

    child(s, build, 0.70)
    with s.thin():
        if k == 1:
            turns = [math.radians(d) for d in range(0, 181, 20)]
            rope = [
                (0.18 + 0.12 * math.sin(a), 0.42 * math.cos(a), 0.80 - 0.76 * math.sin(a))
                for a in turns
            ]
            limb(s, rope, [0.014] * len(rope), Paint((206, 168, 112)), 4)
        elif k == 0:
            hoop(s)
        else:
            ball(s, 0.62, 0.10, 0.11, 0.11, Paint((206, 64, 54)), 9)


# The 1930s to the early 1950s.


def citizen(s: Scene, look: int = 0) -> None:
    """A man of the 1930s and 40s: in a double-breasted suit, a belted raincoat, a bowler with his
    umbrella, or on his way to the works."""
    k, who = dressed(
        look,
        (
            Man(
                (86, 96, 122),
                (84, 92, 114),
                "fedora",
                (112, 112, 118),
                waistcoat=(238, 234, 224),
                skirts=0.18,
                flare=0.012,
                wide_legs=0.022,
                hair="black",
                right=HANGING,
                left=FORTH,
            ),
            Man(
                (206, 184, 140),
                (92, 88, 88),
                "fedora",
                (120, 92, 70),
                skirts=0.50,
                flare=0.045,
                belt=(166, 142, 102),
                hair="brown",
                right=HANGING,
                left=FORTH,
            ),
            Man(
                (70, 72, 80),
                (112, 112, 118),
                "bowler",
                (54, 54, 60),
                waistcoat=(238, 236, 230),
                skirts=0.18,
                flare=0.01,
                hair="grey",
                right=BENT,
                left=HANGING,
                stride=0.18,
            ),
            Man(
                (118, 106, 82),
                (80, 84, 96),
                "cap",
                (116, 108, 96),
                skirts=0.12,
                wide_legs=0.02,
                scarf=(186, 66, 52),
                hair="red",
                pack=(150, 130, 96),
                right=FORTH,
                left=BACK,
                stride=0.22,
            ),
        ),
        (
            (
                0,
                {
                    "coat": (130, 110, 88),
                    "trousers": (122, 104, 84),
                    "hat_colour": (108, 90, 72),
                    "hair": "grey",
                },
            ),
            (
                1,
                {
                    "coat": (112, 126, 116),
                    "trousers": (84, 84, 92),
                    "belt": (84, 96, 88),
                    "hat_colour": (84, 92, 92),
                    "hair": "black",
                },
            ),
        ),
    )
    hands = man(s, who)
    if k == 0:
        papers(s, (hands["right"][0] + 0.04, hands["right"][1], hands["right"][2] + 0.06), 0.24)
    elif k == 1:
        bag(s, hands["right"], (126, 78, 50), (0.44, 0.14, 0.30))
    elif k == 2:
        rolled_umbrella(s, hands["right"])
        bag(s, hands["left"], (66, 48, 42), (0.38, 0.10, 0.26))


def housewife(s: Scene, look: int = 0) -> None:
    """A woman of the 1930s to early 50s: in a coat squared at its shoulders, a print frock and a
    turban, a cardigan, or the new long and full skirt of 1947."""
    k, who = dressed(
        look,
        (
            Woman(
                (96, 122, 104),
                "flared",
                hat="beret",
                hat_colour=(74, 94, 80),
                locks="bob",
                hair="brown",
                collar=(148, 116, 84),
                belt=(64, 60, 54),
                sleeves=1.2,
                stockings=(206, 170, 138),
                right=(0.06, 0.12, -0.50),
                left=FORTH,
                stride=0.17,
            ),
            Woman(
                (214, 96, 84),
                "flared",
                (244, 232, 214),
                "scarf",
                (238, 226, 190),
                hair="black",
                apron=(238, 230, 212),
                right=(0.08, 0.14, -0.48),
                left=HIP,
                stride=0.16,
            ),
            Woman(
                (110, 90, 76),
                "flared",
                locks="bob",
                hair="fair",
                bodice=(230, 188, 96),
                jacket=0.10,
                stockings=(214, 180, 148),
                right=HANGING,
                left=BENT,
                stride=0.17,
            ),
            Woman(
                (62, 72, 110),
                "long",
                hat="wide",
                hat_colour=(236, 228, 210),
                ribbon=(62, 72, 110),
                hair="black",
                bodice=(240, 234, 222),
                jacket=0.14,
                belt=(48, 54, 84),
                stockings=(206, 170, 138),
                right=(0.10, 0.10, -0.48),
                left=CLASPED,
            ),
            Woman(
                (168, 92, 120),
                "flared",
                hat="pillbox",
                hat_colour=(128, 64, 90),
                locks="bob",
                hair="grey",
                collar=(206, 198, 190),
                sleeves=1.15,
                stockings=(206, 170, 138),
                right=(0.08, 0.10, -0.50),
                left=CLASPED,
            ),
        ),
        (
            (
                0,
                {
                    "dress": (156, 68, 64),
                    "hat_colour": (112, 46, 46),
                    "collar": (206, 190, 170),
                    "hair": "black",
                },
            ),
            (
                1,
                {
                    "dress": (86, 128, 166),
                    "trim": (240, 236, 226),
                    "hat_colour": (206, 74, 66),
                    "hair": "fair",
                },
            ),
        ),
    )
    hands = woman(s, who)
    if k == 1:
        loaf: RGB = (214, 160, 92)
        basket(s, hands["right"], (loaf, (112, 150, 66), (206, 72, 54), loaf), 1.1)
    elif k == 2:
        bag(s, hands["right"], (150, 66, 56), (0.34, 0.16, 0.30))
    else:
        colour = ((74, 52, 44), (0, 0, 0), (0, 0, 0), (62, 72, 110), (90, 54, 60))[k]
        bag(s, hands["right"], colour, (0.24, 0.08, 0.17))


def in_shorts(s: Scene, look: int = 0) -> None:
    """A child of the 1930s to early 50s in shorts and long socks or a tunic and plaits, with a
    model aeroplane, a satchel or a kite."""
    k = look % 3

    def build(inner: Scene) -> None:
        if k == 1:
            woman(
                inner,
                Woman(
                    (70, 84, 112),
                    "flared",
                    hat="beret",
                    hat_colour=(164, 52, 48),
                    locks="plaits",
                    hair="fair",
                    bodice=(238, 234, 224),
                    stockings=(236, 232, 222),
                    right=HANGING,
                    left=FORTH,
                    stride=0.2,
                    pack=(146, 92, 56),
                ),
            )
            return
        man(
            inner,
            Man(
                ((188, 148, 84), (0, 0, 0), (98, 128, 104))[k],
                ((96, 92, 92), (0, 0, 0), (120, 104, 78))[k],
                ("cap", "", "")[k],
                (74, 82, 120),
                shorts=True,
                socks=((96, 98, 108), None, (196, 186, 160))[k],
                hair=("brown", "fair", "red")[k],
                right=(0.24, 0.10, 0.30),
                left=BACK,
                stride=0.27,
            ),
        )

    child(s, build, 0.74)
    with s.thin():
        if k == 0:
            plane = Paint((206, 62, 52))
            with s.placed(0.30, 0.22, 1.42, lean=12):
                egg(s, (0.0, 0.0, 0.0), (0.24, 0.04, 0.045), plane, 8, 4)
                s.box((0.0, 0.11), (-0.28, 0.28), (0.0, 0.02), Paint((240, 226, 176)))
                s.box((-0.24, -0.17), (-0.10, 0.10), (0.02, 0.035), Paint((240, 226, 176)))
                sheet(s, [(-0.24, 0.0, 0.0), (-0.15, 0.0, 0.0), (-0.24, 0.0, 0.11)], plane)
        elif k == 2:
            top: Vec = (0.95, 0.50, 2.55)
            limb(s, ((0.24, 0.24, 1.26), top), (0.006, 0.006), Paint((232, 228, 216)), 4)
            for n, (a, b) in enumerate(
                (
                    ((0.0, 0.34), (0.26, 0.0)),
                    ((0.26, 0.0), (0.0, -0.42)),
                    ((0.0, -0.42), (-0.26, 0.0)),
                    ((-0.26, 0.0), (0.0, 0.34)),
                )
            ):
                kite = Paint(((214, 68, 56), (238, 196, 74))[n % 2])
                corners = [(top[0], top[1] + v, top[2] + z) for v, z in ((0.0, 0.0), a, b)]
                sheet(s, corners, kite)


# The 1950s and 60s.


def clerk(s: Scene, look: int = 0) -> None:
    """A man off to the office in a suit, with a hat or without and a briefcase."""
    k = look % 6
    suit = (
        (104, 112, 128),
        (150, 122, 92),
        (72, 84, 116),
        (128, 132, 116),
        (172, 168, 158),
        (112, 80, 70),
    )[k]
    hands = man(
        s,
        Man(
            suit,
            darker(suit, 0.92),
            ("fedora", "", "fedora", "", "fedora", "")[k],
            ((92, 96, 108), BLACK, (126, 104, 82), BLACK, (206, 196, 172), BLACK)[k],
            waistcoat=(240, 238, 230),
            hair=("brown", "black", "grey", "fair", "black", "red")[k],
            skin=(0, 0, 1, 2, 3, 0)[k],
            skirts=0.16,
            flare=0.008,
            right=HANGING,
            left=FORTH,
            stride=0.21,
        ),
    )
    bag(s, hands["right"], ((96, 58, 40), (60, 48, 44))[k % 2], (0.40, 0.10, 0.28))


def shopper(s: Scene, look: int = 0) -> None:
    """A woman out shopping in a full-skirted dress, a scarf over her hair or a small hat on it."""
    k = look % 7
    hands = woman(
        s,
        Woman(
            (
                (204, 62, 58),
                (232, 190, 84),
                (74, 128, 168),
                (222, 140, 156),
                (86, 138, 98),
                (240, 228, 204),
                (146, 96, 150),
            )[k],
            ("full", "flared", "full", "flared", "full", "full", "flared")[k],
            ((244, 238, 226), None, (238, 236, 226), None, (226, 206, 126), (206, 72, 64), None)[k],
            ("", "scarf", "pillbox", "", "scarf", "straw", "pillbox")[k],
            (STRAW, (186, 60, 62), (238, 234, 222), STRAW, (236, 226, 200), STRAW, (112, 70, 116))[
                k
            ],
            locks="bob",
            hair=("brown", "black", "fair", "red", "black", "fair", "brown")[k],
            skin=(0, 1, 0, 0, 3, 0, 2)[k],
            bodice=(None, None, None, (240, 232, 224), None, None, None)[k],
            shoes=(
                (150, 44, 44),
                (70, 48, 40),
                (52, 62, 92),
                (180, 120, 120),
                (58, 48, 42),
                (206, 72, 64),
                (92, 60, 96),
            )[k],
            right=(0.06, 0.24, -0.43),
            left=(0.16, 0.06, -0.34),
            stride=0.17,
        ),
    )
    shopping = (
        (222, 190, 130),
        (92, 120, 92),
        (200, 74, 66),
        (112, 140, 172),
        (190, 150, 96),
        (106, 150, 110),
        (232, 196, 110),
    )[k]
    purse = (
        (60, 46, 44),
        (190, 70, 62),
        (60, 70, 100),
        (240, 232, 220),
        (74, 50, 38),
        (206, 72, 64),
        (112, 70, 116),
    )[k]
    bag(s, hands["right"], shopping, (0.32, 0.18, 0.34))
    bag(s, hands["left"], purse, (0.22, 0.07, 0.14))


def pair_walking(s: Scene, look: int = 0) -> None:
    """A young couple arm in arm."""
    k = look % 3
    with s.placed(0.0, 0.27):
        man(
            s,
            Man(
                ((70, 92, 128), (156, 70, 54), (116, 122, 106))[k],
                ((150, 140, 118), (74, 80, 96), (88, 78, 70))[k],
                hair=("black", "fair", "brown")[k],
                waistcoat=(236, 232, 222),
                right=HANGING,
                left=LINKED,
                stride=0.19,
            ),
        )
    with s.placed(0.02, -0.28):
        woman(
            s,
            Woman(
                ((232, 196, 92), (92, 148, 172), (216, 104, 116))[k],
                ("full", "flared", "mini")[k],
                (None, (240, 236, 226), None)[k],
                locks=("bob", "long", "bob")[k],
                hair=("brown", "red", "fair")[k],
                right=LINKED,
                left=(0.16, 0.02, -0.36),
                stride=0.16,
                shoes=(236, 232, 222) if k == 2 else (70, 48, 44),
            ),
        )


def pram(s: Scene, look: int = 0) -> None:
    """A mother pushing a coach-built pram."""
    k = look % 2
    with s.placed(-0.45):
        woman(
            s,
            Woman(
                ((82, 120, 158), (190, 84, 78))[k],
                "flared",
                None,
                ("scarf", "")[k],
                (238, 230, 210),
                locks="bob",
                hair=("brown", "fair")[k],
                bodice=((236, 232, 220), None)[k],
                right=PUSHING,
                left=PUSHING,
                stride=0.18,
            ),
        )
    body, lining = Paint(((44, 56, 92), (232, 226, 206))[k]), Paint((236, 232, 220))
    chrome = Paint((206, 208, 210))
    with s.placed(0.46):
        for u in (-0.26, 0.30):
            for side in (-0.23, 0.23):
                turns = [2 * math.pi * n / 14 for n in range(15)]
                rim = [(u + 0.19 * math.cos(a), side, 0.19 + 0.19 * math.sin(a)) for a in turns]
                with s.thin():
                    limb(s, rim, [0.016] * 15, chrome, 4)
                    for spot in rim[:-1:2]:
                        s.bar((u, side, 0.19), spot, 0.01, chrome)
        tub = [(0.42, 0.02, 0.24, 0.13), (0.52, 0.02, 0.40, 0.19), (0.72, 0.02, 0.48, 0.22)]
        oval(s, tub, body, 12, (body, lining))
        for side in (-0.23, 0.23):
            s.bar((-0.38, side, 0.74), (-0.72, side, 0.98), 0.02, chrome)
        s.bar((-0.72, -0.23, 0.98), (-0.72, 0.23, 0.98), 0.03, Paint((60, 52, 50)))
        _pram_hood(s, body, 0.225, 0.72, 0.34)
        egg(s, (0.02, 0.0, 0.76), (0.22, 0.13, 0.06), Paint((240, 226, 214)), 8, 4)


def schoolchild(s: Scene, look: int = 0) -> None:
    """A child with a satchel, or one with a ball."""
    k = look % 3
    leather = (156, 98, 54)

    def build(inner: Scene) -> None:
        if k == 1:
            woman(
                inner,
                Woman(
                    (66, 84, 124),
                    "flared",
                    locks="tail",
                    hair="fair",
                    bodice=(240, 236, 226),
                    stockings=(240, 236, 228),
                    pack=leather,
                    right=HANGING,
                    left=FORTH,
                    stride=0.2,
                ),
            )
            return
        man(
            inner,
            Man(
                ((188, 60, 52), (0, 0, 0), (84, 136, 96))[k],
                ((70, 78, 100), (0, 0, 0), (120, 98, 70))[k],
                hair=("brown", "fair", "black")[k],
                skin=(0, 0, 2)[k],
                pack=leather,
                right=BENT,
                left=BACK,
                stride=0.26,
            ),
        )

    child(s, build, 0.74)
    if k == 2:
        ball(s, 0.62, 0.12, 0.12, 0.12, Paint((232, 226, 210)), 10)


def mechanic(s: Scene, look: int = 0) -> None:
    """A workman in blue overalls with his box of tools."""
    k = look % 2
    overalls = ((72, 104, 152), (96, 122, 110))[k]
    hands = man(
        s,
        Man(
            overalls,
            overalls,
            "cap",
            ((76, 82, 96), (70, 64, 58))[k],
            sleeves=((222, 214, 196), (196, 66, 56))[k],
            hair="brown",
            skin=(0, 2)[k],
            right=HANGING,
            left=FORTH,
            stride=0.22,
        ),
    )
    bag(s, hands["right"], ((176, 52, 44), (90, 92, 96))[k], (0.42, 0.16, 0.16))


# The 1970s to the end of the century.


def in_denim(s: Scene, look: int = 0) -> None:
    """A man of the 1970s to 90s: in denim, a bright windcheater, a loose pale suit, leather and
    long hair, or flared trousers."""
    white: RGB = (238, 236, 230)
    k, who = dressed(
        look,
        (
            Man(
                (104, 132, 170),
                DENIM,
                waistcoat=(240, 236, 228),
                hair="brown",
                shoes=white,
                skirts=0.04,
                right=HANGING,
                left=FORTH,
            ),
            Man(
                (224, 76, 66),
                (82, 88, 108),
                sleeves=(62, 112, 178),
                collar=(240, 206, 70),
                hair="fair",
                shoes=white,
                right=FORTH,
                left=BACK,
            ),
            Man(
                (186, 180, 168),
                (178, 172, 162),
                waistcoat=(96, 168, 180),
                skirts=0.17,
                flare=0.02,
                wide_legs=0.02,
                hair="black",
                skin=1,
                shoes=(110, 74, 54),
                right=HANGING,
                left=FORTH,
            ),
            Man(
                (64, 58, 60),
                (92, 118, 156),
                waistcoat=(232, 230, 224),
                hair="brown",
                locks="long",
                beard=True,
                shoes=(112, 80, 58),
                right=HIP,
                left=FORTH,
            ),
            Man(
                (196, 132, 56),
                (130, 84, 58),
                collar=(150, 92, 50),
                wide_legs=0.055,
                hair="black",
                locks="big",
                skin=3,
                shoes=(82, 54, 42),
                skirts=0.06,
                right=FORTH,
                left=BACK,
            ),
        ),
        (
            (
                1,
                {
                    "coat": (64, 142, 112),
                    "sleeves": (240, 206, 70),
                    "collar": (224, 76, 66),
                    "hair": "black",
                },
            ),
            (
                2,
                {
                    "coat": (110, 128, 160),
                    "trousers": (102, 118, 148),
                    "waistcoat": (228, 182, 192),
                    "hair": "fair",
                    "skin": 0,
                },
            ),
        ),
    )
    hands = man(s, who)
    if k == 2:
        bag(s, hands["right"], (84, 60, 50), (0.42, 0.10, 0.28))
    elif k == 0:
        bag(s, hands["right"], (206, 70, 60), (0.48, 0.20, 0.22))


def in_shoulder_pads(s: Scene, look: int = 0) -> None:
    """A woman of the 1970s to 90s: in a suit with shoulders, jeans and a big sweater, a long
    flowered skirt, leggings or a ski jacket."""
    white: RGB = (240, 238, 232)
    k, who = dressed(
        look,
        (
            Woman(
                (196, 62, 112),
                "straight",
                hair="fair",
                locks="big",
                jacket=0.20,
                sleeves=1.35,
                stockings=(70, 62, 70),
                shoes=(60, 44, 54),
                right=HANGING,
                left=FORTH,
                stride=0.17,
            ),
            Woman(
                DENIM,
                "slacks",
                hair="brown",
                locks="big",
                bodice=(238, 196, 76),
                jacket=0.16,
                sleeves=1.35,
                shoes=white,
                right=FORTH,
                left=BACK,
                stride=0.19,
            ),
            Woman(
                (154, 84, 66),
                "long",
                (226, 176, 92),
                hair="red",
                locks="long",
                bodice=(236, 226, 200),
                shoes=(124, 82, 54),
                right=(0.06, 0.20, -0.45),
                left=BENT,
                stride=0.16,
            ),
            Woman(
                (64, 62, 74),
                "slacks",
                hair="black",
                locks="big",
                skin=3,
                bodice=(72, 178, 176),
                jacket=0.24,
                belt=(230, 92, 130),
                sleeves=1.2,
                shoes=white,
                right=FORTH,
                left=BENT,
                stride=0.19,
            ),
            Woman(
                (92, 98, 116),
                "slacks",
                hat="knit",
                hat_colour=(240, 238, 232),
                hair="fair",
                locks="long",
                bodice=(140, 92, 176),
                jacket=0.12,
                sleeves=1.45,
                collar=(236, 120, 150),
                shoes=white,
                right=HANGING,
                left=FORTH,
                stride=0.19,
            ),
        ),
        (
            (0, {"dress": (62, 108, 162), "hair": "brown", "shoes": (44, 48, 62)}),
            (
                3,
                {
                    "dress": (72, 92, 132),
                    "bodice": (234, 116, 74),
                    "belt": None,
                    "hair": "red",
                    "skin": 0,
                },
            ),
        ),
    )
    hands = woman(s, who)
    if k == 0:
        bag(s, hands["right"], (60, 44, 54), (0.26, 0.10, 0.20))
    elif k == 2:
        bag(s, hands["right"], (206, 170, 110), (0.32, 0.16, 0.30))
    elif k == 4:
        bag(s, hands["right"], (238, 236, 226), (0.30, 0.16, 0.36))


def jogger(s: Scene, look: int = 0) -> None:
    """Someone running for their health, a band round their head."""
    k = look % 3
    white: RGB = (240, 238, 232)
    if k == 1:
        woman(
            s,
            Woman(
                (222, 78, 132),
                "slacks",
                hair="brown",
                locks="tail",
                bodice=(120, 206, 196),
                short_sleeves=True,
                shoes=white,
                right=(0.22, -0.02, -0.18),
                left=(-0.14, 0.06, -0.30),
                stride=0.34,
            ),
        )
    else:
        man(
            s,
            Man(
                ((240, 238, 230), (0, 0, 0), (232, 110, 50))[k],
                ((206, 60, 54), (0, 0, 0), (52, 56, 68))[k],
                shorts=True,
                socks=(None, None, (52, 56, 68))[k],
                short_sleeves=True,
                hair=("brown", "brown", "black")[k],
                skin=(1, 0, 3)[k],
                shoes=white,
                right=(0.22, -0.02, -0.18),
                left=(-0.14, 0.06, -0.30),
                stride=0.34,
                stout=1.0,
            ),
        )
    band = Paint(((206, 60, 54), (240, 240, 236), (240, 240, 236))[k])
    with s.thin():
        oval(s, [(1.665, 0.0, 0.112, 0.096), (1.70, 0.0, 0.108, 0.094)], band, 12)


def pushchair(s: Scene, look: int = 0) -> None:
    """A parent pushing a folding chair on wheels: a mother of the 1980s, a father of today."""
    k = look % 3
    white: RGB = (240, 238, 232)
    with s.placed(-0.42):
        if k == 0:
            woman(
                s,
                Woman(
                    DENIM,
                    "slacks",
                    hair="fair",
                    locks="big",
                    bodice=(228, 104, 96),
                    sleeves=1.2,
                    shoes=white,
                    right=PUSHING,
                    left=PUSHING,
                    stride=0.18,
                ),
            )
        else:
            man(
                s,
                Man(
                    ((0, 0, 0), (92, 124, 106), (64, 72, 94))[k],
                    ((0, 0, 0), (84, 100, 130), (170, 156, 128))[k],
                    ("", "ball", "")[k],
                    (54, 60, 78),
                    hood=((0, 0, 0), (82, 112, 96), (58, 64, 84))[k],
                    hair=("fair", "brown", "black")[k],
                    skin=(0, 0, 2)[k],
                    beard=k == 1,
                    shoes=white,
                    right=PUSHING,
                    left=PUSHING,
                    stride=0.20,
                ),
            )
    cloth = Paint(((70, 98, 160), (52, 54, 60), (120, 128, 132))[k])
    frame = Paint((190, 194, 198) if k != 1 else (46, 46, 50))
    with s.placed(0.36), s.thin():
        radius = (0.085, 0.16, 0.14)[k]
        for side in (-0.22, 0.22):
            for u in (-0.22, 0.34):
                tyred(s, (u, side, radius), radius, 0.05, frame, frame, 0.5)
            s.bar((0.34, side, radius), (-0.42, side, 1.02), 0.028, frame)
            s.bar((-0.22, side, radius), (0.02, side, 0.60), 0.028, frame)
        s.bar((-0.42, -0.22, 1.02), (-0.42, 0.22, 1.02), 0.04, Paint((48, 46, 48)))
        seat = [(0.22, -0.18, 0.44), (0.22, 0.18, 0.44), (-0.08, 0.18, 0.40), (-0.08, -0.18, 0.40)]
        back = [
            (-0.08, -0.18, 0.40),
            (-0.08, 0.18, 0.40),
            (-0.24, 0.18, 0.86),
            (-0.24, -0.18, 0.86),
        ]
        sheet(s, seat, cloth)
        sheet(s, back, cloth)
        if k:
            with s.placed(-0.20, 0.0, 0.10):
                _pram_hood(s, cloth, 0.20, 0.72, 0.28)
        tot = Paint(((246, 214, 90), (226, 92, 80), (240, 238, 230))[k])
        egg(s, (-0.02, 0.0, 0.56), (0.13, 0.12, 0.17), tot, 8, 5)
        egg(s, (-0.03, 0.0, 0.78), (0.085, 0.08, 0.09), Paint((234, 190, 160)), 8, 5)
        for side in (-0.06, 0.06):
            limb(
                s,
                ((0.06, side, 0.48), (0.26, side, 0.42)),
                (0.045, 0.035),
                tot.toned(0.9),
                6,
                ends=True,
            )


def skater(s: Scene, look: int = 0) -> None:
    """A youngster on a skateboard."""
    k = look % 2
    with s.thin():
        deck = Paint(((226, 92, 60), (84, 168, 150))[k])
        s.box((-0.40, 0.40), (-0.10, 0.10), (0.11, 0.14), deck)
        for end, way in ((0.40, 1.0), (-0.40, -1.0)):
            tip = [(end, -0.10, 0.14), (end, 0.10, 0.14)]
            sheet(s, [*tip, (end + way * 0.10, 0.07, 0.19), (end + way * 0.10, -0.07, 0.19)], deck)
        for u in (-0.26, 0.26):
            for side in (-0.08, 0.08):
                egg(s, (u, side, 0.045), (0.045, 0.028, 0.045), Paint((240, 234, 214)), 7, 4)

    def build(inner: Scene) -> None:
        man(
            inner,
            Man(
                ((244, 206, 84), (206, 74, 66))[k],
                ((92, 96, 112), (74, 98, 142))[k],
                ("ball", "knit")[k],
                ((60, 104, 160), (64, 66, 76))[k],
                short_sleeves=k == 0,
                shorts=k == 0,
                socks=(240, 238, 232),
                hair=("brown", "fair")[k],
                locks=("short", "long")[k],
                hood=(None, (180, 60, 54))[k],
                shoes=(236, 232, 224),
                wide_legs=0.03,
                right=(0.10, 0.40, -0.22),
                left=(-0.06, 0.42, -0.14),
                stride=0.22,
            ),
        )

    with s.placed(0.0, 0.0, 0.14, turn=62):
        child(s, build, 0.88)


# Today.


def millennial(s: Scene, look: int = 0) -> None:
    """A man of today: in a hooded top with headphones, a blue suit and no tie, a quilted
    waistcoat with his coffee, a checked shirt and a beard, or shorts and a rucksack."""
    white: RGB = (240, 238, 234)
    k, who = dressed(
        look,
        (
            Man(
                (136, 142, 148),
                (62, 72, 98),
                hood=(120, 126, 132),
                hair="brown",
                shoes=white,
                pack=(46, 50, 60),
                right=HIP,
                left=FORTH,
            ),
            Man(
                (76, 104, 152),
                (70, 94, 138),
                waistcoat=(242, 240, 234),
                skirts=0.13,
                flare=0.006,
                hair="black",
                skin=1,
                shoes=(150, 96, 60),
                right=CHIN,
                left=HANGING,
                stout=1.0,
            ),
            Man(
                (64, 70, 82),
                (190, 172, 138),
                sleeves=(126, 154, 178),
                collar=(52, 58, 70),
                hair="grey",
                shoes=(128, 92, 66),
                right=BENT,
                left=FORTH,
                stout=1.22,
            ),
            Man(
                (182, 66, 58),
                (58, 66, 88),
                hat="knit",
                hat_colour=(92, 98, 92),
                hair="red",
                beard=True,
                shoes=(140, 100, 68),
                right=FORTH,
                left=BACK,
                stout=1.04,
            ),
            Man(
                (240, 240, 236),
                (150, 144, 122),
                shorts=True,
                short_sleeves=True,
                skin=3,
                hair="black",
                shoes=(88, 150, 170),
                pack=(226, 140, 52),
                right=FORTH,
                left=BACK,
            ),
        ),
        (
            (
                0,
                {
                    "coat": (206, 100, 64),
                    "hood": (186, 86, 54),
                    "trousers": (62, 64, 72),
                    "pack": (80, 110, 92),
                },
            ),
            (3, {"coat": (72, 114, 106), "hat_colour": (198, 156, 72), "hair": "black", "skin": 1}),
        ),
    )
    hands = man(s, who)
    if k == 0:
        headphones(s, (232, 92, 60))
    elif k == 1:
        phone(s, hands["right"])
        bag(s, hands["left"], (112, 74, 52), (0.40, 0.08, 0.28))
    elif k == 2:
        cup(s, hands["right"])


def today(s: Scene, look: int = 0) -> None:
    """A woman of today: in a quilted jacket with her telephone, a mustard coat, a flowered frock
    and trainers, a long dress and a headscarf, or dressed for the office."""
    white: RGB = (242, 240, 236)
    k, who = dressed(
        look,
        (
            Woman(
                (54, 56, 66),
                "slacks",
                hair="fair",
                locks="tail",
                bodice=(132, 176, 186),
                jacket=0.14,
                sleeves=1.4,
                hood=(116, 158, 168),
                shoes=white,
                right=CHIN,
                left=FORTH,
                stride=0.17,
            ),
            Woman(
                (220, 170, 66),
                "flared",
                hair="black",
                locks="bob",
                collar=(206, 154, 56),
                stockings=(56, 56, 66),
                shoes=white,
                right=(0.10, 0.10, -0.48),
                left=BENT,
                stride=0.18,
            ),
            Woman(
                (228, 120, 110),
                "flared",
                (246, 226, 200),
                hair="brown",
                locks="long",
                bodice=DENIM,
                jacket=0.06,
                shoes=white,
                right=HANGING,
                left=FORTH,
                stride=0.18,
            ),
            Woman(
                (96, 126, 140),
                "long",
                hat="scarf",
                hat_colour=(232, 206, 190),
                skin=1,
                bodice=(96, 126, 140),
                jacket=0.20,
                right=(0.10, 0.12, -0.48),
                left=CLASPED,
                stride=0.15,
            ),
            Woman(
                (70, 74, 88),
                "slacks",
                hair="black",
                locks="big",
                skin=3,
                bodice=(206, 198, 184),
                jacket=0.18,
                belt=(150, 110, 76),
                shoes=(92, 64, 50),
                right=BENT,
                left=HANGING,
                stride=0.18,
            ),
        ),
        (
            (0, {"bodice": (190, 84, 92), "hood": (172, 70, 80), "hair": "black", "skin": 1}),
            (1, {"dress": (104, 126, 94), "collar": (90, 110, 80), "hair": "red"}),
        ),
    )
    hands = woman(s, who)
    if k == 0:
        phone(s, hands["right"])
    elif k == 1:
        bag(s, hands["right"], (126, 60, 60), (0.30, 0.10, 0.22))
    elif k == 2:
        bag(s, hands["right"], (238, 232, 214), (0.34, 0.12, 0.36))
    elif k == 3:
        bag(s, hands["right"], (120, 164, 96), (0.32, 0.16, 0.34))
    else:
        cup(s, hands["right"])
        bag(s, hands["left"], (64, 52, 50), (0.36, 0.10, 0.28))


def with_luggage(s: Scene, look: int = 0) -> None:
    """Someone on their way to the station, their case rolling behind them."""
    k = look % 2
    hold: Vec = (-0.26, 0.06, -0.42)
    if k == 0:
        hands = woman(
            s,
            Woman(
                (66, 72, 92),
                "slacks",
                hair="red",
                locks="long",
                bodice=(202, 92, 78),
                jacket=0.22,
                shoes=(240, 238, 232),
                right=hold,
                left=BENT,
                stride=0.19,
            ),
        )
    else:
        hands = man(
            s,
            Man(
                (190, 160, 112),
                (74, 78, 92),
                skirts=0.28,
                flare=0.015,
                scarf=(70, 96, 130),
                hair="black",
                skin=2,
                right=hold,
                left=FORTH,
            ),
        )
    u, v, _ = hands["right"]
    case = Paint(((70, 152, 162), (62, 66, 78))[k])
    with s.thin(), s.placed(u - 0.34, v, 0.0, lean=18):
        s.box((-0.11, 0.11), (-0.17, 0.17), (0.07, 0.62), case)
        for at in (0.20, 0.35, 0.50):
            s.box((-0.115, 0.115), (-0.175, 0.175), (at, at + 0.02), case.toned(0.82))
        for side in (-0.13, 0.13):
            s.bar((0.09, side * 0.6, 0.62), (0.09, side * 0.6, 1.02), 0.02, Paint((150, 152, 156)))
            egg(s, (0.06, side, 0.035), (0.04, 0.025, 0.04), Paint((44, 44, 48)), 7, 4)


# Dogs and who takes them out.


def _walked(s: Scene, hand: Vec, name: str, ahead: float, aside: float) -> None:
    with s.placed(ahead, aside, turn=4):
        dog(s, name)
    leash(s, hand, (ahead + 0.20, aside, 0.42 if name != "dachshund" else 0.26))


HELD_OUT: Vec = (0.26, 0.08, -0.36)


def dog_of_1900(s: Scene, look: int = 0) -> None:
    """A lady with her terrier or a gentleman with his hound, before the second war."""
    k = look % 2
    with s.placed(-0.40):
        if k == 0:
            hands = woman(
                s,
                Woman(
                    (110, 140, 118),
                    "bell",
                    (232, 224, 198),
                    "wide",
                    (228, 212, 176),
                    ribbon=(96, 124, 104),
                    hair="black",
                    right=HELD_OUT,
                    left=CLASPED,
                ),
            )
        else:
            hands = man(
                s,
                Man(
                    (136, 112, 80),
                    (126, 104, 76),
                    "bowler",
                    (92, 72, 56),
                    skirts=0.3,
                    waistcoat=(206, 184, 132),
                    hair="grey",
                    beard=True,
                    right=HELD_OUT,
                    left=BACK,
                ),
            )
    u, v, z = hands["right"]
    _walked(s, (u - 0.40, v, z), ("terrier", "hound")[k], 0.78, 0.34)


def dog_of_1950(s: Scene, look: int = 0) -> None:
    """Someone of the 1940s to 60s with a dachshund or a poodle."""
    k = look % 2
    with s.placed(-0.40):
        if k == 0:
            hands = man(
                s,
                Man(
                    (122, 112, 92),
                    (92, 90, 92),
                    "cap",
                    (112, 100, 80),
                    skirts=0.4,
                    flare=0.02,
                    scarf=(160, 60, 52),
                    hair="grey",
                    right=HELD_OUT,
                    left=HIP,
                ),
            )
        else:
            hands = woman(
                s,
                Woman(
                    (226, 128, 142),
                    "straight",
                    hat="pillbox",
                    hat_colour=(226, 128, 142),
                    locks="bob",
                    hair="black",
                    bodice=(226, 128, 142),
                    jacket=0.18,
                    shoes=(240, 232, 224),
                    right=HELD_OUT,
                    left=CLASPED,
                    stride=0.16,
                ),
            )
    u, v, z = hands["right"]
    _walked(s, (u - 0.40, v, z), ("dachshund", "poodle")[k], 0.74, 0.34)


def dog_of_today(s: Scene, look: int = 0) -> None:
    """Someone of the 1980s on with a retriever or a terrier."""
    k = look % 3
    white: RGB = (240, 238, 232)
    with s.placed(-0.40):
        if k == 1:
            hands = woman(
                s,
                Woman(
                    DENIM,
                    "slacks",
                    hair="red",
                    locks="tail",
                    bodice=(124, 160, 110),
                    jacket=0.14,
                    sleeves=1.3,
                    shoes=(96, 132, 92),
                    right=HELD_OUT,
                    left=HIP,
                    stride=0.17,
                ),
            )
        else:
            hands = man(
                s,
                Man(
                    ((198, 92, 60), (0, 0, 0), (84, 96, 122))[k],
                    ((92, 104, 130), (0, 0, 0), (160, 144, 112))[k],
                    ("", "", "ball")[k],
                    (196, 64, 56),
                    hair=("brown", "red", "grey")[k],
                    shoes=white,
                    right=HELD_OUT,
                    left=BACK,
                ),
            )
    u, v, z = hands["right"]
    _walked(s, (u - 0.40, v, z), ("retriever", "collie", "terrier")[k], 0.84, 0.36)
