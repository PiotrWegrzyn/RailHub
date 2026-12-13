"""The mega soy sauce brewery, mega miso maker and mega factory as whole-hex sites, measured in
metres by the house (parts.METRE) on the ground of the aircraft works (aircraft.AIR_SITE), whose
middle (22.5, 22.5) is the middle of the cell."""

import math
import random
from collections.abc import Callable, Sequence

from railroads.ui.pixel.art.aircraft import (
    AIR_MIDDLE,
    AIR_SITE,
    Facet,
    _air_block,
    _air_prism,
    _air_show,
)
from railroads.ui.pixel.art.bakeries import _figure, _horse, _wheel
from railroads.ui.pixel.art.commerce import _planks
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import Face, _ledge, _pane, _rod
from railroads.ui.pixel.art.industry import (
    DRESSING,
    GOODS_CRATE,
    MILL_BRICK,
    MILL_GLASS,
    MILL_SLATE,
    WORKS_IRON,
    _crates,
    _girders,
    _mill_window,
    _roof_rows,
    _round_head,
    _tall_chimney,
    _works_engine_house,
    _works_hall,
    _works_office,
    _works_siding,
    _works_wagon,
    _works_water_tower,
)
from railroads.ui.pixel.art.painter import DOORWAY, RGB, Painter, Sprite, along_hex, shade
from railroads.ui.pixel.art.parts import DOOR, METRE, SCALE, _bands, _bar, _patch, _plinth
from railroads.ui.pixel.art.soy_and_miso import (
    INDIGO,
    MISO_BOARDS,
    MISO_BROWN,
    MISO_KAWARA,
    MISO_KOJI,
    MISO_SKIRT,
    MISO_TIMBER,
    SOY_CEDAR,
    SOY_CHAR,
    SOY_DEEP,
    SOY_DOORWAY,
    SOY_GRANITE,
    SOY_KAWARA,
    SOY_PLASTER,
    SOY_SUGI,
    SOY_TIMBER,
    STEAM,
    _miso_carrier,
    _miso_cauldron,
    _miso_firewood,
    _miso_ladder,
    _miso_muro,
    _miso_open_vat,
    _miso_rack,
    _miso_trays,
    _miso_water_tower,
    _sm_at,
    _sm_bale,
    _sm_boards,
    _sm_box,
    _sm_cast,
    _sm_handcart,
    _sm_hoops,
    _sm_noren,
    _sm_open_vat,
    _sm_pent,
    _sm_persimmon,
    _sm_person,
    _sm_pine,
    _sm_roof,
    _sm_rounded,
    _sm_sack,
    _sm_steps,
    _sm_stone_heap,
    _sm_sugidama,
    _sm_taru,
    _sm_taru_stack,
    _sm_tub,
    _sm_walls,
    _sm_well,
    _sm_window,
    _soy_boiler_house,
    _soy_chimney,
    _soy_kura,
    _soy_shop,
    _soy_vat_hall,
)

M = METRE

type UV = tuple[float, float]

# The line a whole-hex site's foot stays inside (scenery.FOOT_REACH, 0.8 of the way from the middle
# of the cell to each edge), in metres across the screen: its half width and the height of its back
# corner over the middle of the cell. The cell is 32 pixels wide at R1, drawn at SCALE.
MSF_FOOT_HALF = 0.8 * 16 / SCALE / M
MSF_FOOT_TOP = 0.8 * 16 / math.sqrt(3) / SCALE / M


def _msf_hex(inset: float = 0.0) -> list[UV]:
    """The corners (u, v) of the ground a whole-hex site stands on, `inset` metres in from the
    foot line: back, right top, right bottom, front, left bottom and left top."""
    slope = MSF_FOOT_TOP / (2 * MSF_FOOT_HALF)
    half = MSF_FOOT_HALF - inset
    top = MSF_FOOT_TOP - inset * math.sqrt(1 + slope * slope)
    side = top - slope * half
    corners = [(0, -top), (half, -side), (half, side), (0, top), (-half, side), (-half, -side)]
    return along_hex(((22.5 + x / 2 + y, 22.5 + x / 2 - y) for x, y in corners), AIR_MIDDLE)


def _msf_clip(points: Sequence[UV], inset: float) -> list[UV]:
    """The part of the outline `points` (u, v) inside the hex set `inset` metres in."""
    hexagon = _msf_hex(inset)
    out = list(points)
    for a, b in zip(hexagon, [*hexagon[1:], hexagon[0]], strict=True):
        kept: list[UV] = []

        def side(q: UV, a: UV = a, b: UV = b) -> float:
            return (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])

        for k, q in enumerate(out):
            r = out[(k + 1) % len(out)]
            sq, sr = side(q), side(r)
            if sq <= 0:
                kept.append(q)
            if (sq <= 0) != (sr <= 0):
                t = sq / (sq - sr)
                kept.append((q[0] + (r[0] - q[0]) * t, q[1] + (r[1] - q[1]) * t))
        out = kept
        if len(out) < 3:
            return []
    return out


def _msf_patch(
    p: Painter,
    points: Sequence[UV],
    surface: str,
    seed: int,
    fray: float = 0.9,
    round_: float = 2.0,
) -> None:
    """Laid ground of `surface` over `points` (u, v), its corners worn round, kept inside the
    hex, its edge frayed into the grass."""
    outline = _msf_clip(_sm_rounded(points, round_), fray + 0.6)
    if outline:
        lay_ground(p, AIR_SITE, outline, surface, fray=fray, seed=seed)


def _msf_shadow_ground() -> list[tuple[float, float]]:
    """The ground the shadows of a whole-hex site fall over, in painter units: the hex a little
    inside the foot line."""
    return [_sm_at(u, v) for u, v in _msf_hex(0.6)]


# The soy sauce brewery -------------------------------------------------------------------------


def _msf_dray(
    p: Painter, u: float, v: float, load: Callable[[float], None], horse: RGB = (92, 64, 44)
) -> None:
    """A flat horse dray 3.6 m long at (u, v) facing +u, `load` drawn on its bed, its horse in
    the shafts."""
    long, half, floor = 3.6, 0.85, 0.95
    wood = (128, 96, 64)
    for du, r in ((0.7, 0.62), (long - 0.6, 0.5)):
        _wheel(p, AIR_SITE, (u + du, v + half, r), r, (96, 70, 48))
    _air_show(p, _air_block(u, u + long, v - half, v + half, floor - 0.16, floor, wood))
    load(floor)
    for du, r in ((0.7, 0.62), (long - 0.6, 0.5)):
        _wheel(p, AIR_SITE, (u + du, v - half - 0.05, r), r, (96, 70, 48))
    for dv in (-0.45, 0.45):
        _bar(
            p, _sm_at(u + long, v + dv, 0.95), _sm_at(u + long + 2.1, v + dv, 1.05), 0.07 * M, wood
        )
    _horse(p, AIR_SITE, u + long + 1.75, v, horse)


def _msf_torii(p: Painter, u: float, v: float) -> None:
    """A small vermilion torii 2.6 m tall, its posts on stone feet, across a path running along u
    at (u, v), and a little shrine of plain timber under a copper-green roof behind it."""
    red, black = (196, 62, 40), (40, 34, 32)
    su = u - 2.4
    _air_show(p, _air_block(su - 0.7, su + 0.7, v - 0.6, v + 0.6, 0, 0.5, SOY_GRANITE))
    _air_show(p, _air_block(su - 0.5, su + 0.5, v - 0.45, v + 0.45, 0.5, 1.5, (176, 140, 96)))
    face = Face(AIR_SITE, su + 0.5, v - 0.45, False)
    _pane(p, face, 0.25, 0.65, 0.7, 1.3, (60, 46, 36))
    roof = (92, 140, 120)
    for side in (-1, 1):
        _air_show(
            p,
            _air_block(
                su - 0.8, su + 0.8, v + side * 0.35, v + side * 0.75, 1.5, 1.75, shade(roof, 0.9)
            ),
        )
    _air_show(p, _air_block(su - 0.85, su + 0.85, v - 0.3, v + 0.3, 1.75, 2.05, roof))
    for dv in (-0.85, 0.85):
        _air_show(p, _air_block(u - 0.09, u + 0.09, v + dv - 0.09, v + dv + 0.09, 0, 2.4, red))
        _air_show(p, _air_block(u - 0.12, u + 0.12, v + dv - 0.12, v + dv + 0.12, 0, 0.18, black))
    _bar(p, _sm_at(u, v - 1.15, 2.05), _sm_at(u, v + 1.15, 2.05), 0.13 * M, red)
    _bar(p, _sm_at(u, v - 1.4, 2.42), _sm_at(u, v + 1.4, 2.5), 0.17 * M, black)
    _bar(p, _sm_at(u, v - 1.3, 2.32), _sm_at(u, v + 1.3, 2.38), 0.1 * M, red)


def _msf_soy_steam_house(
    p: Painter, ground: tuple[float, float, float, float], rng: random.Random
) -> None:
    """The steaming house where the soybeans are steamed and the wheat roasted, on `ground`
    (u0, u1, v0, v1), its ridge along u: low walls of white plaster over black charred-cedar
    boards, two wide doorways on its lit side glowing with the fires under the great steamers,
    split firewood stacked against its end, and a raised smoke lantern of slats along its ridge
    breathing a thick billow of steam."""
    u0, u1, v0, v1 = ground
    wall, rise = 3.8, 1.9
    _air_show(p, _air_block(u0 - 0.12, u1 + 0.12, v0 - 0.12, v1 + 0.12, 0, 0.35, SOY_GRANITE))
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0.35, wall, SOY_PLASTER)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _sm_boards(p, face, 0, long, 0.35, 2.0, SOY_CHAR, 0.9)
        _rod(p, face, (0, 2.0), (long, 2.0), 0.14, SOY_TIMBER)
        for s in _sm_steps(0, long, max(2, round(long / 2.4))):
            _rod(p, face, (s, 0.35), (s, wall), 0.16, SOY_TIMBER)
    long = u1 - u0
    for mid in (long * 0.3, long * 0.7):
        _pane(p, lit, mid - 1.1, mid + 1.1, 0.35, 2.7, SOY_DOORWAY)
        x, y = lit.at(mid, 0.9, -0.3)
        p.blob(x - 0.7 * M, y - 0.35 * M, x + 0.7 * M, y + 0.3 * M, (220, 110, 40))
        p.blob(x - 0.4 * M, y - 0.2 * M, x + 0.4 * M, y + 0.18 * M, (255, 196, 100))
        _rod(p, lit, (mid - 1.2, 2.75), (mid + 1.2, 2.75), 0.18, SOY_TIMBER)
    _pane(p, side, (v1 - v0) / 2 - 0.6, (v1 - v0) / 2 + 0.6, 1.4, 2.4, SOY_DOORWAY)
    _sm_pent(p, lit, -0.2, long + 0.2, 3.35, 0.8, 0.3, SOY_KAWARA)
    _sm_roof(p, ground, wall, rise, SOY_KAWARA, SOY_PLASTER, True, 0.6, 0.4)
    zr = wall + rise
    vm = (v0 + v1) / 2
    box = (u0 + 2.6, u1 - 2.6, vm - 0.8, vm + 0.8)
    vl, vs = _sm_walls(p, *box, zr - 0.3, zr + 1.1, SOY_CHAR)
    for face, run in ((vl, box[1] - box[0]), (vs, 1.6)):
        for s in _sm_steps(0.1, run - 0.1, max(2, round(run / 0.3))):
            _rod(p, face, (s, zr + 0.1), (s, zr + 1.0), 0.06, (96, 88, 82))
    _sm_roof(p, box, zr + 1.1, 0.7, SOY_KAWARA, SOY_CHAR, True, 0.5, 0.35)
    _miso_firewood(p, u1 + 0.2, v0 + 0.6, 3.2)
    for f in (0.3, 0.72):
        x, y = _sm_at(box[0] + (box[1] - box[0]) * f, vm, zr + 1.4)
        _msf_billow(p, x, y, 6.0, rng)


def _msf_billow(p: Painter, x: float, y: float, high: float, rng: random.Random) -> None:
    """A thick white billow of steam rising `high` metres from (x, y), swelling as it drifts up
    and to the right and thinning at its top."""
    blobs = []
    for k in range(10):
        f = k / 9
        r = (0.8 + 1.2 * f) * M
        cx = x + (f * 2.4 + rng.uniform(-0.25, 0.25)) * M
        cy = y - f * high * M
        blobs.append((cx - r, cy - r * 0.85, cx + r, cy + r * 0.85))
    p.soft(blobs[:6], STEAM, 0.92, 0.3)
    p.soft(blobs[5:], STEAM, 0.62, 0.55)


def _msf_watch_tower(p: Painter, u: float, v: float, high: float) -> None:
    """A fire-watch tower `high` to its lookout: four timber legs splayed at their feet on stone
    pads and braced crosswise in two tiers, a ladder up its lit side, a railed lookout and a
    little pyramid roof of black tiles with a bronze alarm bell hung under it."""
    wood, dark = (104, 80, 58), (66, 50, 38)
    foot, head = 1.5, 0.9
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]

    def leg(cu: int, cv: int, z: float) -> tuple[float, float, float]:
        r = foot + (head - foot) * z / high
        return u + cu * r, v + cv * r, z

    braces = []
    for a, b in zip(corners, [*corners[1:], corners[0]], strict=True):
        for z0, z1 in ((0.4, high * 0.5), (high * 0.5, high - 0.2)):
            braces.append((leg(*a, z0), leg(*b, z1)))
            braces.append((leg(*a, z1), leg(*b, z0)))
    back = [q for q in braces if (q[0][0] + q[1][0]) - (q[0][1] + q[1][1]) < 2 * (u - v) - 0.1]
    front = [q for q in braces if q not in back]
    for a, b in back:
        _bar(p, _sm_at(*a), _sm_at(*b), 0.1 * M, shade(wood, 0.7))
    for cu, cv in sorted(corners, key=lambda c: c[0] - c[1]):
        x0, y0 = _sm_at(*leg(cu, cv, 0))
        p.blob(x0 - 0.35 * M, y0 - 0.2 * M, x0 + 0.35 * M, y0 + 0.2 * M, SOY_GRANITE)
        _bar(p, _sm_at(*leg(cu, cv, 0)), _sm_at(*leg(cu, cv, high)), 0.24 * M, wood)
    for a, b in front:
        _bar(p, _sm_at(*a), _sm_at(*b), 0.1 * M, wood)
    _miso_ladder(p, (u - 0.3, v - foot - 1.2), (u - 0.3, v - head - 0.1, high))
    _air_show(p, _air_block(u - 1.2, u + 1.2, v - 1.2, v + 1.2, high, high + 0.18, dark))
    rail = high + 1.0
    for cu, cv in corners:
        _bar(
            p,
            _sm_at(u + cu * 1.1, v + cv * 1.1, high),
            _sm_at(u + cu * 1.1, v + cv * 1.1, high + 2.1),
            0.1 * M,
            dark,
        )
    for a, b in zip(corners, [*corners[1:], corners[0]], strict=True):
        _bar(
            p,
            _sm_at(u + a[0] * 1.1, v + a[1] * 1.1, rail),
            _sm_at(u + b[0] * 1.1, v + b[1] * 1.1, rail),
            0.07 * M,
            wood,
        )
    bx, by = _sm_at(u, v, high + 1.75)
    _bar(p, (bx, by - 0.25 * M), (bx, by), 0.05 * M, dark)
    p.polygon(
        [
            (bx - 0.18 * M, by),
            (bx + 0.18 * M, by),
            (bx + 0.3 * M, by + 0.55 * M),
            (bx - 0.3 * M, by + 0.55 * M),
        ],
        (118, 92, 54),
    )
    p.blob(bx - 0.3 * M, by + 0.45 * M, bx + 0.3 * M, by + 0.65 * M, (90, 70, 42))
    eave, apex = high + 2.1, high + 3.1
    rim = [(u - 1.55, v - 1.55), (u + 1.55, v - 1.55), (u + 1.55, v + 1.55), (u - 1.55, v + 1.55)]
    top = (u, v, apex)
    _air_show(
        p,
        [
            Facet(((a[0], a[1], eave), (b[0], b[1], eave), top), SOY_KAWARA, (u, v, eave - 1))
            for a, b in zip(rim, [*rim[1:], rim[0]], strict=True)
        ],
    )
    x, y = _sm_at(*top)
    _bar(p, (x, y), (x, y - 0.5 * M), 0.12 * M, shade(SOY_KAWARA, 0.7))


def mega_soy_sauce_brewery() -> Sprite:
    """A famous old soy sauce brewery filling its cell: along the back a long vat hall of black
    boards with a ventilator along its ridge and six great kioke vats under its lean-to, a noren
    the deep red-brown of soy over its door, a boiler house and the brewery's own tall brick
    chimney bearing its mark, and a timber fire-watch tower with its bell rising behind the kura;
    down one side a row of three kura storehouses with their gables to the yards, down the other a
    long moromi storehouse of namako tiles and white plaster; in the middle a steaming house
    glowing with its fires and breathing steam from the lantern on its ridge beside a koji room of
    clay; on the street the brewer's shop and house with a red-brown bengara lattice front, a
    noren the deep red-brown of soy and a great sugidama under its eaves; in the yards a well, a
    stack of bamboo vat hoops, two empty vats being hooped, casks stacked high, bales of soybeans
    and the brewers at work; a horse dray loaded with casks and a handcart of casks on the street,
    and a little shrine with a vermilion torii by the lane in under a black pine."""
    rng = random.Random(47)
    p = Painter(76, 96, (38, 62))
    hall = (7.0, 33.0, 39.5, 45.3)
    boiler = (35.4, 41.0, 30.4, 35.0)
    kuras = [
        ((-1.5, 5.5, 30.2, 37.0), 6.8, 3.6, 1, False),
        ((-3.0, 4.5, 19.0, 26.4), 8.6, 0.0, 2, True),
        ((-2.5, 4.0, 9.4, 15.8), 6.4, 3.4, 1, False),
    ]
    store = (37.0, 44.0, 12.6, 27.4)
    shop = (15.0, 34.5, 0.6, 8.2)
    steam = (10.4, 21.0, 19.4, 25.0)
    muro = (24.6, 30.2, 18.0, 25.6)
    _msf_patch(
        p,
        [(6.0, 26.4), (33.6, 26.4), (34.0, 31.6), (33.6, 36.4), (6.6, 36.4), (5.6, 30.0)],
        "gravel",
        600,
    )
    _msf_patch(
        p,
        [
            (5.8, 9.8),
            (35.6, 9.0),
            (36.2, 13.0),
            (36.4, 30.0),
            (33.0, 26.6),
            (33.0, 18.0),
            (24.0, 17.4),
            (9.6, 18.6),
            (5.8, 18.4),
        ],
        "gravel",
        604,
    )
    _msf_patch(p, [(7.0, -1.0), (14.4, -1.0), (14.6, 10.4), (7.0, 10.4)], "earth", 601)
    _msf_patch(p, [(14.0, -3.6), (37.0, -3.6), (37.0, 0.4), (14.0, 0.4)], "flagstones", 602, 0.6)
    _msf_patch(p, [(35.0, -1.0), (42.0, -1.0), (42.0, 12.2), (35.0, 12.2)], "gravel", 603)
    _msf_patch(p, [(33.0, 27.6), (44.0, 27.6), (44.0, 38.6), (33.0, 38.6)], "gravel", 605)
    solids = [_sm_box(*g, w + 3.2) for g, w, *_ in kuras]
    solids += [
        _sm_box(hall[0], hall[1], hall[2] - 3.0, hall[3], 7.6),
        _sm_box(*shop, 8.8),
        _sm_box(*store, 10.2),
        _sm_box(*steam, 5.6),
        _sm_box(*muro, 4.8),
        _sm_box(*boiler, 4.8),
    ]
    _sm_cast(p, _msf_shadow_ground(), solids, 0.3)
    _msf_watch_tower(p, 2.6, 40.4, 10.5)
    _soy_chimney(p, 38.0, 43.6, 22.0)
    _soy_vat_hall(p, hall, 5.4, 2.3, (11.2, 14.0, 16.8, 19.6, 22.4, 25.2), 3.0, (27.2, 30.2), True)
    face = Face(AIR_SITE, hall[0], hall[2], True)
    _sm_noren(p, face, 27.3, 30.1, 3.9, 1.1, SOY_DEEP, SOY_PLASTER)
    _soy_boiler_house(p, boiler)
    _sm_taru_stack(p, 36.0, 28.4, 3, 1, 1)
    g, w, boards, windows, crest = kuras[0]
    _soy_kura(p, g, w, 2.7, True, "shaded", windows, crest, boards)
    _sm_well(p, 9.6, 31.0)
    _sm_hoops(p, 14.0, 33.4, 1.25, 7)
    _sm_open_vat(p, 21.4, 31.4, 1.0, 2.2)
    _sm_open_vat(p, 24.8, 30.0, 1.0, 2.2)
    _sm_person(p, 23.4, 29.0, INDIGO, "band", 0.4)
    _sm_person(p, 17.6, 30.6, INDIGO, "band")
    _sm_taru_stack(p, 28.6, 33.2, 3, 2, 2)
    g, w, boards, windows, crest = kuras[1]
    _soy_kura(p, g, w, 2.9, True, "shaded", windows, crest, boards)
    for k in range(3):
        _sm_bale(p, 5.6, 25.4 - 0.6 * k, 0, 0.8, 0.27)
    _sm_bale(p, 5.6, 25.1, 0.48, 0.8, 0.27)
    _msf_soy_steam_house(p, steam, rng)
    _miso_muro(p, muro, 3.2, rng, SOY_KAWARA, 0.5)
    _sm_person(p, 18.6, 18.0, (88, 56, 40), "band", 0.3)
    for k in range(4):
        _sm_bale(p, 22.4, 18.4 - 0.6 * k, 0, 0.8, 0.27)
    for k in range(3):
        _sm_bale(p, 22.4, 18.1 - 0.6 * k, 0.48, 0.8, 0.27)
    g, w, boards, windows, crest = kuras[2]
    _soy_kura(p, g, w, 2.6, True, "shaded", windows, crest, boards)
    _sm_taru_stack(p, 5.4, 11.4, 2, 3, 2)
    for u in (8.4, 9.0, 9.6):
        _sm_sack(p, u, 17.0, (232, 228, 214), 0.7)
    _sm_taru_stack(p, 31.0, 12.4, 3, 2, 2)
    _soy_kura(p, store, 7.4, 3.0, False, "shaded", 3, True, 3.8)
    _msf_torii(p, 9.2, 3.0)
    _sm_pine(p, 6.6, 6.0, 5.6, rng)
    front = _soy_shop(p, shop, 6.4)
    x, y = front.at(19.5 * 0.42 - 0.55, 3.25, 1.05)
    _sm_sugidama(p, x, y, 0.72, SOY_SUGI)
    _sm_taru_stack(p, 35.4, 9.6, 2, 2, 2)

    def dray_casks(z: float) -> None:
        for du, dv in ((0.5, -0.4), (0.5, 0.4), (1.2, -0.4), (1.2, 0.4), (1.9, -0.4), (1.9, 0.4)):
            _sm_taru(p, 35.0 + du, 3.6 + dv, z, 0.3, 0.6)
        for du in (0.85, 1.55):
            _sm_taru(p, 35.0 + du, 3.6, z + 0.6, 0.3, 0.6)

    _sm_person(p, 35.4, 2.0, INDIGO, "band", 0.5)
    _msf_dray(p, 35.0, 3.6, dray_casks)

    def casks(z: float) -> None:
        for du, dv in (
            (0.4, 0.3),
            (0.4, 0.85),
            (1.05, 0.3),
            (1.05, 0.85),
            (1.7, 0.3),
            (1.7, 0.85),
        ):
            _sm_taru(p, 22.0 + du, -2.2 + dv, z, 0.28, 0.56)
        for du, dv in ((0.72, 0.58), (1.38, 0.58)):
            _sm_taru(p, 22.0 + du, -2.2 + dv, z + 0.56, 0.28, 0.56)

    _sm_person(p, 21.4, -1.3, INDIGO, "band", 0.5)
    _sm_handcart(p, 22.0, -2.2, casks)
    _sm_person(p, 27.6, -1.6, (88, 56, 40), "hat", 0.4)
    _sm_person(p, 31.4, -2.4, (122, 110, 150), "hair")
    _sm_pine(p, 45.0, 11.0, 5.4, rng)
    return p.sprite()


# The miso maker -------------------------------------------------------------------------------


def _msf_miso_storehouse(
    p: Painter,
    ground: tuple[float, float, float, float],
    wall: float,
    rise: float,
    doors: Sequence[float],
    windows: Sequence[float],
) -> Face:
    """The great storehouse where the miso ripens on `ground` (u0, u1, v0, v1), two storeys
    `wall` high, its ridge along u: a granite plinth, a skirt of dark timber boards, thick white
    plaster above with a heavy band under the eaves, deep doorways `doors` metres along its lit
    wall with plaster doors swung open and a noren the brown of miso hung in each under a little
    roof, barred windows with plaster shutters at `windows` along it on the upper floor, a heavy
    roof of black tiles with a white-striped ridge and a ventilator of slats along it. Returns its
    lit wall."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    _air_show(p, _air_block(u0 - 0.15, u1 + 0.15, v0 - 0.15, v1 + 0.15, 0, 0.5, SOY_GRANITE))
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0.5, wall, SOY_PLASTER)
    for face, run in ((lit, long), (side, deep)):
        _sm_boards(p, face, 0, run, 0.5, 2.3, MISO_SKIRT, 0.75)
        _ledge(p, face, 0, run, 2.4, 0.18, 0.22, SOY_PLASTER)
        _ledge(p, face, 0, run, wall * 0.55, 0.14, 0.18, SOY_PLASTER)
        _ledge(p, face, 0, run, wall, 0.34, 0.5, SOY_PLASTER)
        _ledge(p, face, 0, run, wall - 0.55, 0.18, 0.22, SOY_PLASTER)
    for door in doors:
        _pane(p, lit, door - 1.1, door + 1.1, 0.5, 2.9, shade(SOY_PLASTER, 0.9), o=0.14)
        _pane(p, lit, door - 0.9, door + 0.9, 0.5, 2.7, shade(SOY_PLASTER, 0.8), o=0.22)
        _pane(p, lit, door - 0.7, door + 0.7, 0.5, 2.5, SOY_DOORWAY, o=0.22)
        for s0 in (door - 1.95, door + 1.15):
            _pane(p, lit, s0, s0 + 0.8, 0.55, 2.8, SOY_PLASTER, o=0.34)
            _pane(p, lit, s0 + 0.1, s0 + 0.7, 0.65, 2.7, shade(SOY_PLASTER, 0.94), o=0.36)
        _sm_noren(p, lit, door - 0.72, door + 0.72, 2.45, 1.05, MISO_BROWN, SOY_PLASTER)
        _sm_pent(p, lit, door - 1.6, door + 1.6, 3.5, 0.85, 0.35, MISO_KAWARA)
    for s in windows:
        _sm_window(p, lit, s - 0.4, wall - 1.9, 0.8, 0.8, SOY_PLASTER)
    for s in (deep * 0.3, deep * 0.7):
        _sm_window(p, side, s - 0.4, wall - 1.9, 0.8, 0.8, SOY_PLASTER)
    _sm_roof(p, ground, wall, rise, MISO_KAWARA, SOY_PLASTER, True, 0.7, 0.45, True)
    zr = wall + rise
    vm = (v0 + v1) / 2
    for a, b in ((u0 + 3.0, u0 + long / 2 - 1.5), (u0 + long / 2 + 1.5, u1 - 3.0)):
        box = (a, b, vm - 0.75, vm + 0.75)
        vl, vs = _sm_walls(p, *box, zr - 0.3, zr + 1.0, MISO_TIMBER)
        for face, run in ((vl, b - a), (vs, 1.5)):
            for t in _sm_steps(0.1, run - 0.1, max(2, round(run / 0.3))):
                _rod(p, face, (t, zr + 0.1), (t, zr + 0.9), 0.06, (140, 104, 70))
        _sm_roof(p, box, zr + 1.0, 0.65, MISO_KAWARA, MISO_TIMBER, True, 0.5, 0.35)
    return lit


def _msf_miso_lean_to(
    p: Painter,
    span: tuple[float, float],
    v: float,
    deep: float,
    vats: Sequence[float],
    rng: random.Random,
) -> None:
    """A lean-to of dark timber posts under a roof of weathered cedar boards along the lit wall
    standing at `v`, from `span` (u0, u1) along it and `deep` metres out, sheltering great squat
    cedar vats of ripening miso at `vats` (u) along it, each pressed down with a heap of river
    stones on its lid."""
    u0, u1 = span
    eave = v - deep
    top, low = 4.5, 3.4
    face = Face(AIR_SITE, u0, v, True)
    _sm_pent(p, face, 0, u1 - u0, top, deep + 0.3, top - low, MISO_BOARDS)
    _rod(p, face, (0, low - 0.1), (u1 - u0, low - 0.1), 0.2, MISO_SKIRT, deep)
    things: list[tuple[float, Callable[[], None]]] = []
    for u in _sm_steps(u0 + 0.15, u1 - 0.15, max(2, round((u1 - u0) / 3.4))):

        def post(u: float = u) -> None:
            _air_show(
                p, _air_block(u - 0.12, u + 0.12, eave - 0.12, eave + 0.12, 0, low, MISO_SKIRT)
            )

        things.append((u - eave + 0.5, post))
    for u in vats:

        def vat(u: float = u) -> None:
            _sm_tub(p, u, eave + 1.35, 1.15, 1.6, rng, SOY_CEDAR, 1.5)

        things.append((u - eave - 1.35, vat))
    for _, draw in sorted(things, key=lambda t: t[0]):
        draw()


def _msf_miso_shop(p: Painter, ground: tuple[float, float, float, float], wall: float) -> Face:
    """The miso maker's shop and house on `ground` (u0, u1, v0, v1), two storeys along the
    street: a shop front of fine dark timber lattice under a deep pent roof of black tiles, its
    wide doorway hung with a noren the brown of miso, white plaster above with slatted windows, a
    gable end of dark boards and plaster and a heavy tiled roof. Returns its front."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    lattice = (70, 50, 36)
    _air_show(p, _air_block(u0 - 0.1, u1 + 0.1, v0 - 0.1, v1 + 0.1, 0, 0.35, SOY_GRANITE))
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0.35, wall, SOY_PLASTER)
    low = 3.1
    _pane(p, lit, 0, long, 0.35, low, SOY_DOORWAY)
    door = (long * 0.38, long * 0.38 + 3.0)
    for a, b in ((0.2, door[0] - 0.2), (door[1] + 0.2, long - 0.2)):
        _pane(p, lit, a, b, 0.35, low - 0.2, (40, 30, 24))
        for t in _sm_steps(a, b, max(2, round((b - a) / 0.2))):
            _rod(p, lit, (t, 0.4), (t, low - 0.25), 0.08, lattice)
        for z in (0.9, low - 0.3):
            _rod(p, lit, (a, z), (b, z), 0.1, shade(lattice, 0.8))
    _pane(p, lit, door[0], door[1], 0.35, 1.5, (150, 122, 92))
    _pane(p, lit, door[0], door[1], 0.35, 0.55, (110, 88, 66))
    for t in (0.0, door[0] - 0.1, door[1] + 0.1, long):
        _rod(p, lit, (t, 0.35), (t, low), 0.24, MISO_TIMBER)
    _rod(p, lit, (0, low), (long, low), 0.22, MISO_TIMBER)
    _sm_noren(p, lit, door[0] + 0.1, door[1] - 0.1, low - 0.85, 1.05, MISO_BROWN, SOY_PLASTER)
    for k in range(4):
        a = long * (0.07 + 0.24 * k)
        _pane(p, lit, a, a + 1.8, low + 1.0, low + 2.0, shade(SOY_PLASTER, 0.86), o=0.05)
        for t in _sm_steps(a + 0.15, a + 1.65, 7):
            _pane(p, lit, t - 0.06, t + 0.06, low + 1.1, low + 1.9, SOY_DOORWAY, o=0.06)
    _sm_boards(p, side, 0, deep, 0.35, low, MISO_SKIRT, 0.75)
    _rod(p, side, (0, low), (deep, low), 0.22, MISO_TIMBER)
    _sm_window(p, side, deep / 2 - 0.4, low + 1.0, 0.8, 0.8, SOY_PLASTER)
    _sm_pent(p, lit, -0.2, long + 0.2, low + 0.6, 1.0, 0.45, MISO_KAWARA)
    _sm_roof(p, ground, wall, 2.4, MISO_KAWARA, SOY_PLASTER, True, 0.7, 0.45, True)
    return lit


def _msf_miso_tub_display(p: Painter, u: float, v: float) -> None:
    """Small open tubs of miso set out for sale on a low bench before the shop: red, white and
    dark miso heaped in each, a wooden scoop in one."""
    _air_show(p, _air_block(u, u + 3.2, v - 0.35, v + 0.35, 0, 0.45, (120, 92, 64)))
    for k, paste in enumerate(((150, 92, 50), (214, 176, 118), (98, 58, 36), (176, 116, 64))):
        cu = u + 0.45 + 0.75 * k
        _air_show(p, _air_prism(cu, v, 0.45, 0.85, 0.3, 0.32, 12, SOY_CEDAR, cap=False))
        top = [
            _sm_at(cu + 0.3 * math.cos(t), v + 0.3 * math.sin(t), 0.88)
            for t in _sm_steps(0, 2 * math.pi, 14)
        ]
        p.polygon(top, paste)
        x, y = _sm_at(cu - 0.05, v + 0.05, 0.95)
        p.blob(x - 0.16 * M, y - 0.08 * M, x + 0.12 * M, y + 0.06 * M, shade(paste, 1.15))


def _msf_miso_bale_shed(p: Painter, ground: tuple[float, float, float, float], wall: float) -> None:
    """An open shed of dark timber posts under a roof of black tiles along u on `ground`
    (u0, u1, v0, v1), straw bales of soybeans stacked high under it."""
    u0, u1, v0, v1 = ground
    posts = [(u, v) for v in (v0, v1) for u in _sm_steps(u0, u1, max(1, round((u1 - u0) / 3)))]
    for u, v in posts:
        if v == v1:
            _air_show(p, _air_block(u - 0.1, u + 0.1, v - 0.1, v + 0.1, 0, wall, MISO_TIMBER))
    for tier in range(3):
        for k in range(round((u1 - u0 - 0.6) / 0.95)):
            for j in range(3):
                vv = v1 - 0.55 - j * 0.6 - 0.3 * (tier % 2)
                if vv - 0.3 < v0:
                    continue
                _sm_bale(p, u0 + 0.3 + 0.95 * k + 0.1 * tier, vv, 0.48 * tier, 0.85, 0.27)
    for u, v in posts:
        if v == v0:
            _air_show(p, _air_block(u - 0.1, u + 0.1, v - 0.1, v + 0.1, 0, wall, MISO_TIMBER))
    _rod(p, Face(AIR_SITE, u0, v0, True), (0, wall - 0.1), (u1 - u0, wall - 0.1), 0.16, MISO_TIMBER)
    _sm_roof(p, ground, wall, 1.4, MISO_KAWARA, None, True, 0.55, 0.4)


def mega_miso_maker() -> Sprite:
    """A great miso works filling its cell: along the back a long two-storey storehouse of thick
    white plaster over a skirt of dark timber under a heavy roof of black tiles with ventilators
    along its ridge, and under the cedar-board lean-to along it a row of six great squat cedar
    vats, each pressed down with a heap of river stones; koji rooms of clay breathing warm haze
    from the ventilators on their ridges, a steaming house glowing with its fires, soybeans
    steaming in two great iron cauldrons before it, a water tower of a great cedar tub on a timber
    stage and a shed of straw bales of soybeans; on the street the miso maker's shop with a dark
    lattice front, a noren the brown of miso and tubs of red, white and dark miso set out for
    sale; in the yard four great vats crowned with river stones, a worker up a ladder setting
    stones on one, a vat being packed and a man carrying beans to it, a heap of river stones, a
    well, a rack of koji trays, sacks of koji, firewood, persimmon trees and the miso makers at
    work, and a handcart of river stones on the street."""
    rng = random.Random(71)
    p = Painter(76, 92, (38, 60))
    store = (6.0, 32.0, 39.6, 45.8)
    koji = [(-1.3, 4.3, 32.6, 39.0), (-2.6, 4.0, 23.4, 30.6)]
    steam = (-1.6, 6.4, 12.0, 18.2)
    shop = (14.6, 32.6, 0.8, 8.0)
    sheds = (34.6, 43.0, 3.4, 8.6)
    koji_house = (37.4, 43.4, 13.6, 29.4)
    _msf_patch(
        p,
        [
            (6.6, 26.0),
            (13.0, 25.6),
            (13.0, 17.0),
            (28.0, 17.0),
            (28.4, 25.6),
            (34.0, 26.0),
            (36.2, 30.0),
            (33.6, 36.6),
            (6.6, 36.4),
            (5.4, 31.0),
        ],
        "gravel",
        640,
    )
    _msf_patch(
        p,
        [(4.8, 8.8), (16.0, 8.8), (16.4, 17.8), (12.4, 21.0), (7.4, 21.0), (4.8, 18.0)],
        "earth",
        641,
    )
    _msf_patch(p, [(13.6, -3.4), (34.0, -3.4), (34.0, 0.6), (13.6, 0.6)], "flagstones", 642, 0.6)
    _msf_patch(p, [(33.4, 0.6), (43.4, 0.6), (43.4, 12.6), (33.4, 12.6)], "gravel", 643)
    _msf_patch(p, [(33.8, 30.0), (43.0, 30.0), (43.0, 38.8), (33.8, 38.8)], "earth", 644)
    _msf_patch(
        p, [(25.0, 9.4), (36.4, 9.4), (36.4, 26.0), (29.0, 24.0), (25.0, 18.0)], "gravel", 645
    )
    solids = [
        _sm_box(store[0], store[1], store[2] - 3.4, store[3], 11.4),
        _sm_box(*shop, 8.8),
        _sm_box(*koji_house, 5.8),
        _sm_box(*steam, 5.6),
        _sm_box(*sheds, 4.2),
        _sm_box(38.3, 41.7, 36.3, 39.7, 10.6),
    ]
    solids += [_sm_box(*g, 5.6) for g in koji]
    _sm_cast(p, _msf_shadow_ground(), solids, 0.3)
    _miso_muro(p, koji[0], 3.4, rng, MISO_KAWARA, 0.6)
    _msf_miso_storehouse(p, store, 7.6, 2.8, (5.0, 13.0, 21.0), (9.0, 17.0))
    _msf_miso_lean_to(
        p, (store[0], store[1]), store[2], 3.4, (8.6, 11.4, 14.2, 17.0, 19.8, 22.6), rng
    )
    _miso_muro(p, koji[1], 3.4, rng, MISO_KAWARA, 0.6)
    _miso_water_tower(p, 40.0, 38.0, 7.4)
    for k in range(4):
        _sm_bale(p, 34.4, 35.4 - 0.6 * k, 0, 0.8, 0.27)
    for k in range(3):
        _sm_bale(p, 34.4, 35.1 - 0.6 * k, 0.48, 0.8, 0.27)
    _sm_well(p, 9.6, 30.6)
    _sm_stone_heap(p, 29.6, 31.6, 0, 1.3, rng, 0.7)
    _sm_person(p, 28.2, 30.4, (150, 96, 58), "band", 0.6)
    _miso_open_vat(p, 23.4, 31.2, 1.05, 1.4)
    _miso_carrier(p, 25.6, 29.4, INDIGO)
    _miso_rack(p, 30.0, 22.0, 4)
    _sm_person(p, 31.0, 20.6, (150, 96, 58), "band")
    yard = [(15.6, 22.8), (19.4, 22.8), (23.2, 22.8), (17.6, 19.2)]
    for u, v in sorted(yard, key=lambda q: q[0] - q[1]):
        _sm_tub(p, u, v, 1.15, 2.0, rng, SOY_CEDAR, 1.5)
        if (u, v) == yard[3]:
            _miso_ladder(p, (u + 0.2, v - 2.0), (u + 0.2, v - 1.1, 2.0))
            _sm_person(p, u + 0.2, v - 1.55, INDIGO, "band", 0.3, 1.0)
    for u in (22.4, 23.0, 23.6, 22.7):
        _sm_sack(p, u, 18.4 if u != 22.7 else 19.0, MISO_KOJI)
    _sm_person(p, 21.2, 17.2, INDIGO, "band", 0.4)
    _msf_soy_steam_house(p, steam, rng)
    _miso_cauldron(p, 9.6, 15.4, rng)
    _miso_cauldron(p, 12.8, 13.6, rng)
    _miso_firewood(p, 7.6, 10.2, 2.6)
    _sm_person(p, 11.6, 11.4, INDIGO, "band", 0.4)
    for k in range(3):
        _sm_bale(p, 15.0, 14.2 - 0.6 * k, 0, 0.8, 0.27)
    for k in range(2):
        _sm_bale(p, 15.0, 13.9 - 0.6 * k, 0.48, 0.8, 0.27)
    _miso_trays(p, 27.0, 12.0, 6)
    _sm_persimmon(p, 34.4, 26.6, 5.2, rng)
    _miso_muro(p, koji_house, 3.6, rng, MISO_KAWARA, 0.6)
    _sm_persimmon(p, 6.0, 4.6, 5.6, rng)
    _msf_miso_shop(p, shop, 6.4)
    _msf_miso_bale_shed(p, sheds, 3.0)
    _msf_miso_tub_display(p, 17.0, -0.9)
    _sm_person(p, 21.0, -1.6, (122, 110, 150), "hair")
    _sm_person(p, 22.0, -2.0, (176, 150, 120), "hair")

    def stones(z: float) -> None:
        _sm_stone_heap(p, 27.6, -1.6, z, 0.75, rng, 0.8)

    _sm_handcart(p, 26.4, -2.2, stones)
    _sm_person(p, 31.6, -1.6, (110, 82, 56), "band", 0.5)
    _sm_persimmon(p, 45.0, 12.0, 4.8, rng)
    return p.sprite()


# The factory ----------------------------------------------------------------------------------


def _msf_works_crane(p: Painter, u: float, v: float) -> None:
    """A hand-cranked yard crane of cast iron at (u, v): a tapering post on a stone bed, a jib
    reaching 4 m back over the yard held by tie rods, a crank and winding drum on the post and a
    chain hanging from the jib's head with a crate on its hook."""
    iron = WORKS_IRON
    _air_show(p, _air_block(u - 0.8, u + 0.8, v - 0.8, v + 0.8, 0, 0.4, SOY_GRANITE))
    _air_show(p, _air_prism(u, v, 0.4, 5.2, 0.32, 0.2, 8, iron))
    head = (u - 3.8, v + 0.4, 5.0)
    _bar(p, _sm_at(u, v, 1.2), _sm_at(*head), 0.28 * M, shade(iron, 1.1))
    _bar(p, _sm_at(u, v, 5.2), _sm_at(*head), 0.1 * M, shade(iron, 0.8))
    _bar(p, _sm_at(u, v, 5.2), _sm_at(u - 1.9, v + 0.2, 3.1), 0.08 * M, shade(iron, 0.8))
    x, y = _sm_at(u + 0.35, v - 0.35, 1.6)
    p.blob(x - 0.35 * M, y - 0.35 * M, x + 0.35 * M, y + 0.35 * M, shade(iron, 0.7))
    _bar(p, (x, y), (x + 0.5 * M, y - 0.4 * M), 0.08 * M, shade(iron, 1.3))
    hook = (head[0], head[1], 3.0)
    _bar(p, _sm_at(*head), _sm_at(*hook), 0.05 * M, (50, 48, 48))
    x, y = _sm_at(hook[0], hook[1])
    p.blob(x - 0.7 * M, y - 0.3 * M, x + 0.7 * M, y + 0.3 * M, (40, 40, 40), 70)
    _air_show(
        p,
        _air_block(
            hook[0] - 0.6, hook[0] + 0.6, hook[1] - 0.6, hook[1] + 0.6, 1.8, 3.0, GOODS_CRATE
        ),
    )


def _msf_buffer(p: Painter, u: float, v: float, facing: int) -> None:
    """A buffer stop at the end of a siding at (u, v) facing `facing` along u: a frame of old
    rails and a timber beam across the track painted red."""
    for dv in (-0.72, 0.72):
        _bar(
            p,
            _sm_at(u - facing * 1.4, v + dv, 0.1),
            _sm_at(u, v + dv, 1.0),
            0.12 * M,
            (90, 88, 90),
        )
    _air_show(
        p,
        _air_block(
            u - 0.2 * facing - 0.15,
            u - 0.2 * facing + 0.15,
            v - 1.1,
            v + 1.1,
            0.7,
            1.2,
            (176, 52, 40),
        ),
    )


def _msf_crate_dray(p: Painter, u: float, v: float) -> None:
    """A horse dray at (u, v) facing +u loaded with crated goods."""

    def load(z: float) -> None:
        for du, dv, h in ((0.3, -0.75, 1.0), (0.3, 0.05, 1.2), (1.6, -0.75, 1.2), (1.6, 0.05, 0.9)):
            _air_show(
                p, _air_block(u + du, u + du + 1.2, v + dv, v + dv + 0.7, z, z + h, GOODS_CRATE)
            )
            _rod(
                p,
                Face(AIR_SITE, u + du, v + dv, True),
                (0, z + h * 0.5),
                (1.2, z + h * 0.5),
                0.06,
                shade(GOODS_CRATE, 0.72),
            )

    _msf_dray(p, u, v, load, (70, 50, 40))


def _msf_platform(p: Painter, ground: tuple[float, float, float, float]) -> None:
    """A loading platform of brick 1.1 m high along a siding on `ground` (u0, u1, v0, v1), its
    edge of dressed stone towards the track."""
    u0, u1, v0, v1 = ground
    lit, side = _sm_walls(p, u0, u1, v0, v1, 0, 1.1, (150, 72, 54))
    for face, run in ((lit, u1 - u0), (side, v1 - v0)):
        for z in (0.3, 0.6, 0.9):
            _rod(p, face, (0, z), (run, z), 0.025, (120, 58, 44))
    _air_show(p, _air_block(u0, u1, v0 - 0.15, v0 + 0.5, 1.1, 1.22, (184, 178, 164)))
    _air_show(p, _air_block(u0, u1, v0 + 0.5, v1, 1.1, 1.18, (138, 132, 124)))


def _msf_cart_shed(p: Painter, ground: tuple[float, float, float, float]) -> None:
    """The works' stable and cart shed on `ground` (u0, u1, v0, v1), one storey of red brick
    under slates: two arched cart doors on its lit side, one standing open on the dark inside,
    small round-headed windows along its shaded side, cream bands and a louvred vent on its
    ridge."""
    m = M
    u0, u1, v0, v1 = ground
    length, depth, high = (u1 - u0) * m, (v1 - v0) * m, 4.4 * m
    top = p.hall(*_sm_at((u0 + u1) / 2, (v0 + v1) / 2), length, depth, high, MILL_BRICK, None)
    left, front, right, _ = top
    _plinth(p, top, high, MILL_BRICK, 0.6 * m)
    _bands(p, left, front, right, 0.3 * m, DRESSING, shade(DRESSING, 0.78))
    for k, t in enumerate((0.3, 0.72)):
        p.polygon(_round_head(left, front, length, t, 3.3 * m, high - 3.5 * m, high), DRESSING)
        p.polygon(_round_head(left, front, length, t, 2.7 * m, high - 3.2 * m, high), DOORWAY)
        if k:
            p.polygon(_round_head(left, front, length, t, 2.7 * m, high - 3.2 * m, high), DOOR)
            for f in (-0.33, 0.0, 0.33):
                _patch(
                    p,
                    left,
                    front,
                    (t + f * 2.7 / (u1 - u0) - 0.004, t + f * 2.7 / (u1 - u0) + 0.004),
                    (high - 2.6 * m, high),
                    shade(DOOR, 0.7),
                )
    for t in (0.25, 0.5, 0.75):
        _mill_window(
            p, front, right, depth, t, 0.9 * m, (1.1 * m, 2.6 * m), shade(MILL_GLASS, 0.85)
        )
    p.gable(top, 2.4 * m, MILL_SLATE, MILL_BRICK)
    _roof_rows(p, top, 2.4 * m, MILL_SLATE)
    cx, cy = _sm_at((u0 + u1) / 2, (v0 + v1) / 2)
    vent = p.hall(cx, cy - high - 1.9 * m, 3.0 * m, 1.2 * m, 0.9 * m, (66, 62, 60), None)
    for t in (0.2, 0.4, 0.6, 0.8):
        _patch(p, vent[0], vent[1], (t - 0.03, t + 0.03), (0.15 * m, 0.8 * m), (40, 38, 38))
    p.gable(vent, 0.5 * m, MILL_SLATE, (66, 62, 60))


def mega_factory() -> Sprite:
    """A whole works quarter filling its cell: a four-storey red-brick office block with a
    pediment over its entrance and a clock tower rising from its roof on the corner by the road;
    three long red-brick halls under north-light roofs of glazed teeth round a yard paved in setts,
    with rows of round-headed windows under cream arches and arched loading doors with hoists; an
    engine house and two tall round chimneys smoking at the back and a brick water tower carrying a
    riveted iron tank by the gate; along the front a siding where two vans and an open wagon of
    crated goods stand at a loading platform between buffer stops, a hand crane lifting a crate,
    a horse dray loaded with crates, crates, girders and planks stacked in the yard and the hands
    at work."""
    m = M
    p = Painter(76, 110, (38, 74))

    def at(u: float, v: float) -> tuple[float, float]:
        return _sm_at(u, v)

    def mid(g: tuple[float, float, float, float]) -> tuple[float, float]:
        return at((g[0] + g[1]) / 2, (g[2] + g[3]) / 2)

    hall_a = (6.0, 29.0, 33.6, 44.6)
    hall_b = (-2.5, 9.0, 15.5, 33.6)
    hall_c = (35.0, 47.4, 17.0, 33.0)
    office = (1.5, 17.5, 4.0, 13.5)
    engine = (29.0, 35.6, 36.0, 42.0)
    platform = (14.0, 36.0, 1.3, 3.6)
    shed = (37.6, 44.6, 4.0, 14.0)
    _msf_patch(
        p,
        [
            (9.6, 15.0),
            (17.8, 14.6),
            (17.8, 3.4),
            (37.4, 3.4),
            (37.4, 16.2),
            (34.6, 16.4),
            (34.4, 33.0),
            (9.8, 33.0),
        ],
        "setts",
        700,
        round_=1.2,
    )
    _msf_patch(p, [(1.0, 0.2), (17.6, 0.2), (17.6, 4.0), (1.0, 4.0)], "flagstones", 701, 0.5)
    _msf_patch(
        p, [(29.0, 34.0), (43.0, 33.6), (43.4, 40.6), (37.0, 43.6), (29.0, 43.4)], "cinders", 702
    )
    _msf_patch(p, [(36.6, -0.4), (44.0, -0.4), (44.6, 3.6), (36.6, 3.6)], "setts", 703, round_=1.0)
    solids = [
        _sm_box(*hall_a, 13.8),
        _sm_box(*hall_b, 10.2),
        _sm_box(*hall_c, 12.8),
        _sm_box(*office, 17.0),
        _sm_box(*engine, 8.6),
        _sm_box(38.0, 43.0, 35.0, 40.0, 15.0),
        _sm_box(*platform, 1.2),
        _sm_box(*shed, 6.0),
    ]
    _sm_cast(p, _msf_shadow_ground(), solids, 0.3)
    _tall_chimney(p, *at(17.0, 46.6), 66 * m, 1.4)
    _works_hall(p, *mid(hall_a), (23 * m, 11 * m, 11 * m), 8, door=4)
    _tall_chimney(p, *at(33.6, 45.4), 58 * m, 1.25)
    _works_engine_house(p, *mid(engine), (6.6 * m, 6 * m, 7 * m))
    _works_water_tower(p, *at(40.5, 37.5))
    _works_hall(p, *mid(hall_b), (11.5 * m, 18.1 * m, 7.4 * m), 4, door=1)
    _planks(p, *at(27.0, 30.0), 5, 1)
    _girders(p, *at(15.0, 29.0), 6, 3)
    _figure(p, AIR_SITE, 19.0, 29.4, (70, 74, 86), head="cap")
    _crates(p, *at(30.0, 25.0), (3, 2, 1))
    _msf_works_crane(p, 23.0, 24.0)
    _figure(p, AIR_SITE, 23.2, 24.4, (96, 80, 66), head="cap")
    _figure(p, AIR_SITE, 24.6, 22.0, (70, 74, 86), head="cap")
    _crates(p, *at(14.0, 22.0), (2, 1))
    _works_hall(p, *mid(hall_c), (12.4 * m, 16 * m, 10 * m), 4, door=1)
    _msf_crate_dray(p, 22.0, 14.0)
    _figure(p, AIR_SITE, 21.2, 12.6, (60, 60, 66), head="top")
    _crates(p, *at(33.0, 12.0), (2, 2))
    _figure(p, AIR_SITE, 31.6, 8.6, (96, 80, 66), head="cap")
    _crates(p, *at(33.4, 15.2), (2, 1))
    _msf_cart_shed(p, shed)
    _horse(p, AIR_SITE, 40.6, 1.4, (92, 64, 44))
    _figure(p, AIR_SITE, 42.6, 0.6, (70, 74, 86), head="cap")
    _works_office(p, *mid(office), 16 * m, 9.5 * m)
    _msf_platform(p, platform)
    _crates(p, *at(19.0, 2.6), (3, 2))
    _crates(p, *at(29.0, 2.6), (2, 1))
    _figure(p, AIR_SITE, 25.0, 2.6, (70, 74, 86), head="cap", z=1.2)
    _figure(p, AIR_SITE, 33.6, 2.4, (96, 80, 66), head="cap", z=1.2)
    _works_siding(p, at(12.6, -0.8), at(38.0, -0.8))
    _msf_buffer(p, 13.2, -0.8, -1)
    for u, covered in ((17.4, True), (25.0, False), (32.6, True)):
        _works_wagon(p, *at(u, -0.8), covered)
    _msf_buffer(p, 37.4, -0.8, 1)
    _figure(p, AIR_SITE, 9.0, -1.8, (40, 40, 48), head="top")
    return p.sprite()
