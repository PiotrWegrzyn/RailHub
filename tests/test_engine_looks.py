import itertools
import math
from collections.abc import Callable

import numpy as np
import pytest

from railroads.sim.goods import Good
from railroads.sim.grids import HexGrid
from railroads.sim.trains import ENGINE_LENGTHS, GENERATIONS, Car, Power, Train
from railroads.sim.trains import ENGINES as ROSTER
from railroads.ui.pixel import trains
from railroads.ui.pixel.models import RGB, Model
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.train_layer import (
    TrainLayer,
    engine_looks,
    engine_picture,
    shown_heading,
)
from railroads.ui.pixel.train_scale import COUPLING, SCALE
from railroads.ui.pixel.trains import (
    CARS,
    COACH_KINDS,
    DRAWN_AT,
    ENGINES,
    HEADINGS,
    MODELS,
    Drawings,
    EngineModel,
    FinePainter,
    Look,
    _area,
    _patched,
    engine_look,
    train_sprites,
    turned,
)
from railroads.ui.pixel.wagons import PLANE_PARTS, car_half

COUPLED = ["en57", "kiha40", "kiha40_ribbons", "kiha40_cream"]


def sheet_key() -> tuple[float, ...]:
    projection = PixelProjection.of(HexGrid(rows=10, cols=10, km_per_cell=2.0), 0.0, 1.0)
    return tuple(float(v) for v in projection.matrix.ravel())


def test_every_engine_that_can_be_bought_has_a_look() -> None:
    looks = set(ENGINES)

    assert looks == set(ROSTER)


@pytest.mark.parametrize("name", list(ROSTER))
def test_every_engine_is_drawn_as_long_as_the_simulation_counts_it(name: str) -> None:
    model = ENGINES[name]

    units = 2 * model.half
    if model.tender is not None:
        units += COUPLING + 2 * model.tender_half
    units += sum(COUPLING + 2 * half for _, half in model.sections)
    if model.tail is not None:
        units += COUPLING + 2 * model.tail_half

    assert units * SCALE == pytest.approx(ENGINE_LENGTHS[name], abs=0.0006)


def test_a_train_is_drawn_as_long_as_the_simulation_counts_it() -> None:
    train = Train("Goods", engine="flying_scotsman")
    train.cars = [Car(Good.COAL, generation=n) for n in (1, 2, 3)] + [Car(Good.PASSENGERS)]

    look, middle = TrainLayer._parts(train)[-1]

    generation = train.cars[-1].built_as(ROSTER["flying_scotsman"])
    assert look == (Good.PASSENGERS, False, generation)
    end = middle + car_half(Good.PASSENGERS, generation) * SCALE
    assert end == pytest.approx(train.length, abs=0.001)


def test_a_maglev_with_a_power_car_at_its_back_is_drawn_as_long_as_the_simulation_counts_it() -> (
    None
):
    train = Train("Maglev", engine="transrapid")
    train.cars = [Car(Good.PASSENGERS, dining=True)] + [Car(Good.PASSENGERS) for _ in range(4)]

    look, middle = TrainLayer._parts(train)[-1]

    assert look == (Look.TAIL, "transrapid")
    assert middle + ENGINES["transrapid"].tail_half * SCALE == pytest.approx(
        train.length, abs=0.001
    )


def test_steam_engines_and_only_they_have_a_chimney() -> None:
    steam = {name for name, engine in ROSTER.items() if engine.power == Power.STEAM}

    smoking = {name for name, model in ENGINES.items() if model.chimney is not None}

    assert smoking == steam


def test_every_engine_looks_different() -> None:
    sprites = train_sprites(sheet_key())

    pictures = set()
    for name in ENGINES:
        x, y, width, height, _, _ = sprites.place((Look.ENGINE, name), 0.0)
        pictures.add(sprites.image[y : y + height, x : x + width].tobytes())

    assert len(pictures) == len(ENGINES)


def test_an_express_leads_its_coaches_with_the_dining_car() -> None:
    layer = TrainLayer.__new__(TrainLayer)
    train = Train("Express", engine="a4")
    train.cars = [Car(Good.PASSENGERS, dining=True), Car(Good.PASSENGERS, load=10.0)]

    looks = [look for look, _ in layer._parts(train)]

    generation = ROSTER["a4"].top_generation
    assert looks == [
        (Look.ENGINE, "a4"),
        (Look.TENDER, "a4"),
        (Look.DINING, generation),
        (Good.PASSENGERS, True, generation),
    ]


def plane_train() -> Train:
    train = Train("Aircraft works", engine="su46")
    train.cars = [Car(Good.PLANES, load=1.0) for _ in range(12)]
    return train


def test_plane_wagons_along_a_train_carry_one_part_or_another() -> None:
    train = plane_train()

    looks = [look for look, _ in TrainLayer._parts(train)][1:]

    parts = {look[2] for look in looks}
    assert parts <= set(PLANE_PARTS)
    assert len(parts) > 1
    assert all(look in MODELS for look in looks)


def test_a_plane_wagon_keeps_its_part_from_one_frame_to_the_next() -> None:
    train = plane_train()
    first = TrainLayer._parts(train)

    again = TrainLayer._parts(train)

    assert again == first


def test_cars_behind_a_maglev_are_drawn_in_its_own_look() -> None:
    train = Train("Maglev", engine="transrapid")
    train.cars = [
        Car(Good.PASSENGERS, dining=True),
        Car(Good.PASSENGERS, load=10.0),
        Car(Good.MAIL),
    ]

    looks = [look for look, _ in TrainLayer._parts(train)]

    assert looks == [
        (Look.ENGINE, "transrapid"),
        (Look.SECTION, Look.DINING),
        (Look.SECTION, Good.PASSENGERS, True),
        (Look.SECTION, Good.MAIL, False),
        (Look.TAIL, "transrapid"),
    ]


def express_called(engine: str, livery: str | None) -> Train:
    wanted = (Look.ENGINE, engine) if livery is None else (Look.ENGINE, engine, livery)
    names = (f"Express {number}" for number in itertools.count(1))
    return Train(next(name for name in names if engine_look(engine, name) == wanted), engine=engine)


@pytest.mark.parametrize(("livery", "streak"), [(None, "n700"), ("pink", "series500")])
def test_coaches_behind_a_high_speed_train_are_drawn_in_its_livery(
    livery: str | None, streak: str
) -> None:
    train = express_called("n700", livery)
    train.cars = [
        Car(Good.PASSENGERS, dining=True),
        Car(Good.PASSENGERS, load=10.0),
        Car(Good.MAIL),
    ]

    looks = [look for look, _ in TrainLayer._parts(train)][1:-1]

    generation = ROSTER["n700"].top_generation
    assert looks == [
        (Look.COACH, streak, "dining", generation),
        (Look.COACH, streak, "full", generation),
        (Look.COACH, streak, "mail", generation),
    ]
    assert all(look in MODELS for look in looks)


def test_older_coaches_asked_for_behind_the_bullet_train_stay_as_they_were_built() -> None:
    train = Train("Express", engine="shinkansen")
    train.cars = [Car(Good.PASSENGERS, load=10.0, generation=3)]

    look, _ = TrainLayer._parts(train)[1]

    assert look == (Good.PASSENGERS, True, 3)


def test_a_high_speed_train_runs_with_a_second_engine_at_its_back_in_its_livery() -> None:
    train = express_called("n700", "pink")
    train.cars = [Car(Good.PASSENGERS)]

    last, _ = TrainLayer._parts(train)[-1]

    assert last == (Look.TAIL, "n700", "pink")
    assert last in MODELS


def test_a_bullet_train_with_its_own_coaches_is_drawn_as_long_as_the_simulation_counts_it() -> None:
    train = Train("Express", engine="shinkansen")
    train.cars = [Car(Good.PASSENGERS, dining=True), Car(Good.PASSENGERS), Car(Good.MAIL)]

    look, middle = TrainLayer._parts(train)[-1]

    assert look == (Look.TAIL, "shinkansen")
    assert middle + ENGINES["shinkansen"].tail_half * SCALE == pytest.approx(
        train.length, abs=0.001
    )


def test_an_engine_shown_in_a_livery_has_the_engine_at_its_back_in_it_too() -> None:
    train = Train("", engine="n700")

    looks = [look for look, _ in TrainLayer._parts(train, (Look.ENGINE, "n700", "pink"))]

    assert looks == [(Look.ENGINE, "n700", "pink"), (Look.TAIL, "n700", "pink")]


def test_a_maglev_runs_with_a_second_one_turned_round_behind_its_cars() -> None:
    train = Train("Maglev", engine="transrapid")
    train.cars = [Car(Good.PASSENGERS) for _ in range(2)]

    parts = TrainLayer._parts(train)

    (last, last_back), (_, car_back) = parts[-1], parts[-2]
    assert last == (Look.TAIL, "transrapid")
    assert last_back > car_back


def test_a_train_of_newer_wagons_is_longer() -> None:
    old, new = Train("Old", engine="su46"), Train("New", engine="su46")
    old.cars = [Car(Good.COAL, generation=2) for _ in range(4)]
    new.cars = [Car(Good.COAL, generation=6) for _ in range(4)]

    (_, old_back), (_, new_back) = TrainLayer._parts(old)[-1], TrainLayer._parts(new)[-1]

    assert new_back > old_back


@pytest.mark.parametrize("generation", range(1, GENERATIONS + 1))
def test_the_dining_car_is_on_the_sheet_and_unlike_a_coach(generation: int) -> None:
    sprites = train_sprites(sheet_key())

    def picture(look: object, heading: int) -> np.ndarray:
        x, y, width, height, _, _ = sprites.place(look, 2 * math.pi * heading / HEADINGS)
        return sprites.image[y : y + height, x : x + width]

    unlike = [
        not np.array_equal(
            picture((Look.DINING, generation), heading),
            picture((Good.PASSENGERS, True, generation), heading),
        )
        for heading in range(HEADINGS)
    ]

    assert (Look.DINING, generation) in MODELS
    assert any(unlike)


def test_an_engine_is_pictured_on_its_own_with_its_tender_behind_it() -> None:
    projection = PixelProjection.of(HexGrid(rows=10, cols=10, km_per_cell=2.0), 0.0, 1.0)
    sprites = train_sprites(sheet_key())
    name = next(name for name, model in ENGINES.items() if model.tender is not None)
    _, _, engine_width, _, _, _ = sprites.place((Look.ENGINE, name), 0.0)

    pixels = engine_picture(sprites, projection.matrix, name)

    assert pixels.shape[2] == 4
    assert pixels[..., 3].any()
    assert pixels.shape[1] > engine_width


def test_an_engine_pictured_finer_is_as_many_times_as_big_with_more_colours() -> None:
    projection = PixelProjection.of(HexGrid(rows=10, cols=10, km_per_cell=2.0), 0.0, 1.0)
    sprites = train_sprites(sheet_key())
    coarse = engine_picture(sprites, projection.matrix, "flying_scotsman")

    fine = engine_picture(sprites, projection.matrix, "flying_scotsman", 3)

    assert 2.2 * coarse.shape[1] < fine.shape[1] < 3.5 * coarse.shape[1]
    assert len(np.unique(fine.reshape(-1, 4), axis=0)) > len(
        np.unique(coarse.reshape(-1, 4), axis=0)
    )


def test_every_livery_an_engine_comes_in_has_a_look() -> None:
    liveries = [
        (name, livery) for name, model in ENGINES.items() for livery, _, _ in model.liveries
    ]

    looks = [look for name, livery in liveries for look in engine_looks(name, livery)]

    assert liveries
    assert all(look in MODELS for look in looks)


def test_about_a_quarter_of_sm42s_come_yellow() -> None:
    names = [f"Diesel {number}" for number in range(1, 801)]

    yellow = [
        name for name in names if engine_look("sm42", name) == (Look.ENGINE, "sm42", "yellow")
    ]

    assert 0.2 < len(yellow) / len(names) < 0.3


def test_a_train_keeps_the_livery_its_name_picks() -> None:
    names = [f"Diesel {number}" for number in range(1, 41)]

    picked, again = [engine_look("sm42", n) for n in names], [engine_look("sm42", n) for n in names]

    assert picked == again
    assert {(Look.ENGINE, "sm42"), (Look.ENGINE, "sm42", "yellow")} == set(picked)


def test_a_train_is_drawn_in_the_livery_its_name_picks() -> None:
    name = next(
        f"Diesel {number}"
        for number in range(1, 100)
        if engine_look("sm42", f"Diesel {number}") != (Look.ENGINE, "sm42")
    )
    train = Train(name, engine="sm42")

    (look, _), *_ = TrainLayer._parts(train)

    assert look == (Look.ENGINE, "sm42", "yellow")


def test_an_engine_with_no_other_liveries_always_wears_its_own() -> None:
    names = [f"Steam engine {number}" for number in range(1, 41)]

    looks = {engine_look("planet", name) for name in names}

    assert looks == {(Look.ENGINE, "planet")}


def parts_of(model: EngineModel) -> list:
    makes = [model.engine, *(make for make, _ in model.sections)]
    if model.tender is not None:
        makes.append(model.tender)
    if model.tail is not None:
        makes.append(model.tail)
    return makes


@pytest.mark.parametrize("name", list(ENGINES))
def test_every_engine_is_built_whole(name: str) -> None:
    model = ENGINES[name]

    models = [make() for whole in (model, *model.wearing.values()) for make in parts_of(whole)]

    assert all(model.faces for model in models)


def test_engines_are_painted_unlike_each_other() -> None:
    paints = {
        name: frozenset(face.color for face in ENGINES[name].engine().faces) for name in ENGINES
    }

    alike = [(a, b) for a, b in itertools.combinations(ENGINES, 2) if paints[a] == paints[b]]

    assert not alike


def test_an_engine_of_several_sections_has_each_drawn_behind_it() -> None:
    train = Train("Coal", engine="shen24")

    parts = TrainLayer._parts(train)

    sections = len(ENGINES["shen24"].sections)
    assert [look for look, _ in parts] == [
        (Look.ENGINE, "shen24"),
        *((Look.UNIT, "shen24", index) for index in range(sections)),
    ]
    assert all(back < next_back for (_, back), (_, next_back) in itertools.pairwise(parts))


@pytest.mark.parametrize("livery", [None, *ENGINES["kiha40"].wearing])
def test_an_engine_of_several_sections_wears_one_livery_from_end_to_end(
    livery: str | None,
) -> None:
    train = express_called("kiha40", livery)

    looks = [look for look, _ in TrainLayer._parts(train)]

    worn = ("kiha40",) if livery is None else ("kiha40", livery)
    assert looks == [(Look.ENGINE, *worn), (Look.UNIT, *worn, 0), (Look.TAIL, *worn)]


@pytest.mark.parametrize("livery", [None, *ENGINES["general"].wearing])
def test_an_engine_with_a_tender_wears_one_livery_from_end_to_end(livery: str | None) -> None:
    train = express_called("general", livery)

    looks = [look for look, _ in TrainLayer._parts(train)]

    worn = ("general",) if livery is None else ("general", livery)
    assert looks == [(Look.ENGINE, *worn), (Look.TENDER, *worn)]


@pytest.mark.parametrize("livery", list(ENGINES["general"].wearing))
def test_a_tender_in_another_livery_is_painted_otherwise(livery: str) -> None:
    own = {face.color for face in MODELS[(Look.TENDER, "general")]().faces}

    worn = {face.color for face in MODELS[(Look.TENDER, "general", livery)]().faces}

    assert worn != own


@pytest.mark.parametrize("livery", list(ENGINES["kiha40"].wearing))
def test_every_part_of_an_engine_of_several_sections_is_painted_in_its_livery(livery: str) -> None:
    def paints(make: Callable[[], Model]) -> set[RGB]:
        return {face.color for face in make().faces}

    whole = ENGINES["kiha40"].wearing[livery]
    worn = paints(whole.engine) - paints(ENGINES["kiha40"].engine)

    parts = [paints(make) for make in parts_of(whole)]

    assert worn
    assert all(len(part & worn) > len(worn) / 2 for part in parts)


@pytest.mark.parametrize(
    "streak",
    [
        "transrapid",
        "hst",
        "impuls",
        "et167",
        "lint",
        "flirt",
        "budd_rdc",
        "vt98",
        *COUPLED,
    ],
)
def test_a_set_has_coaches_in_its_own_colours(streak: str) -> None:
    half = car_half(Good.PASSENGERS, GENERATIONS)

    coach = CARS[streak].coach(half, "full")

    leading = {face.color for face in CARS[streak].model().faces}
    assert {face.color for face in coach.faces} & leading


@pytest.mark.parametrize("kind", COACH_KINDS)
@pytest.mark.parametrize(
    "streak",
    ["et167", "lint", "flirt", "budd_rdc", "vt98", *COUPLED],
)
def test_the_coaches_of_a_unit_meet_half_way_between_the_cars(streak: str, kind: str) -> None:
    halves = [car_half(Good.PASSENGERS, generation) for generation in range(4, GENERATIONS + 1)]

    coaches = [CARS[streak].coach(half, kind) for half in halves]

    reaches = [max(abs(u) for face in coach.faces for u, _, _ in face.corners) for coach in coaches]
    joints = [half + COUPLING / 2 for half in halves]
    assert reaches == pytest.approx(joints, abs=0.003)


def test_a_painted_shape_is_cut_up_whole_with_the_last_patch_on_top() -> None:
    square = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    white, red, blue = (255, 255, 255), (200, 0, 0), (0, 0, 200)
    band = [(-0.5, 0.2), (0.6, 0.2), (0.6, 0.7), (-0.5, 0.7)]
    triangle = [(0.6, 0.9), (0.8, 0.5), (0.4, 0.5)]

    pieces = _patched(square, white, [(red, band), (blue, triangle)])

    areas = dict.fromkeys((white, red, blue), 0.0)
    for shape, color in pieces:
        areas[color] += _area(shape)
    assert areas == pytest.approx({white: 0.65, red: 0.27, blue: 0.08})


def test_an_engine_drawn_elsewhere_is_pictured_from_that_drawing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    projection = PixelProjection.of(HexGrid(rows=10, cols=10, km_per_cell=2.0), 0.0, 1.0)
    sprites = train_sprites(sheet_key())
    index = turned(shown_heading(projection.matrix))
    painters = [
        FinePainter(sheet_key(), look, DRAWN_AT) for look in engine_looks("flying_scotsman")
    ]
    drawings = [painter.drawing(index) for painter in painters]
    expected = engine_picture(sprites, projection.matrix, "flying_scotsman", 4)
    monkeypatch.setattr(trains, "DRAWINGS", Drawings())
    monkeypatch.setattr(trains, "_picture", None)
    for painter, drawing in zip(painters, drawings, strict=True):
        painter.keep(index, drawing)

    pictured = engine_picture(sprites, projection.matrix, "flying_scotsman", 4)

    assert len(painters) == 2
    assert np.array_equal(pictured, expected)


@pytest.mark.parametrize("name", [n for n, e in ROSTER.items() if e.own_cars])
def test_a_unit_of_several_cars_is_drawn_with_as_many_as_it_carries_in_itself(name: str) -> None:
    train = Train("Unit", engine=name)
    train.cars = [Car(Good.PASSENGERS) for _ in range(ROSTER[name].cars)]

    parts = TrainLayer._parts(train)

    assert len(parts) == ROSTER[name].cars


def test_a_unit_of_several_cars_is_as_long_as_it_is_drawn() -> None:
    train = Train("Unit", engine="en57")
    train.cars = [Car(Good.PASSENGERS) for _ in range(3)]

    length = train.length

    assert length == ENGINE_LENGTHS["en57"]
