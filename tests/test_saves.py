import json
import pickle
import zipfile
import zlib
from enum import Enum
from io import BytesIO
from pathlib import Path
from types import BuiltinFunctionType, FunctionType

import numpy as np
import pytest

from builders import played_game
from railroads.saves import (
    MAGIC,
    SAVE_FORMAT,
    ReusedMemory,
    SaveError,
    Saves,
    _Pickler,
    imported_name,
    milestone_name,
    milestones_of,
    name_problem,
    snapshot,
    snapshot_steps,
    unpickled_steps,
)
from railroads.sim.constructions import BuildingKind

ATOMS = (Enum, type, FunctionType, BuiltinFunctionType, set, frozenset, str, bytes, int, float)


def differences(a: object, b: object, path: str = "saved", seen: set | None = None) -> list[str]:
    """Where two object graphs differ, field by field, arrays by value."""
    seen = set() if seen is None else seen
    if (id(a), id(b)) in seen:
        return []
    seen.add((id(a), id(b)))
    if type(a) is not type(b):
        return [f"{path}: {type(a).__name__} != {type(b).__name__}"]
    if isinstance(a, np.ndarray):
        numbers = a.dtype.kind in "fc"
        return [] if np.array_equal(a, b, equal_nan=numbers) else [path]
    if isinstance(a, np.random.Generator):
        same = a.bit_generator.state == b.bit_generator.state
        return [] if same else [path]
    if isinstance(a, dict):
        if set(a) != set(b):
            return [f"{path}: keys differ"]
        found: list[str] = []
        for key in a:
            found += differences(a[key], b[key], f"{path}[{key!r}]", seen)
        return found
    if isinstance(a, list | tuple):
        if len(a) != len(b):
            return [f"{path}: lengths differ"]
        found = []
        for index, (x, y) in enumerate(zip(a, b, strict=True)):
            found += differences(x, y, f"{path}[{index}]", seen)
        return found
    if isinstance(a, ATOMS) or a is None:
        return [] if a == b else [path]
    fields = dict(vars(a)) if hasattr(a, "__dict__") else {}
    for slot in getattr(type(a), "__slots__", ()):
        if hasattr(a, slot):
            fields[slot] = getattr(a, slot)
    found = []
    for name, value in fields.items():
        found += differences(value, getattr(b, name), f"{path}.{name}", seen)
    return found


def test_a_loaded_game_is_the_game_saved(tmp_path: Path) -> None:
    saves = Saves(tmp_path)
    saved = played_game()

    saves.save("My railway", saved)
    loaded = saves.load("My railway")

    assert differences(saved, loaded) == []
    assert loaded.game.constructions.station_ends((2, 2)) == (3, 9)
    assert loaded.game.railway.trains[0].stops == saved.game.railway.trains[0].stops
    assert loaded.clock == saved.clock
    assert loaded.camera == (4.5, 6.0, 2)


def test_a_loaded_game_plays_on_as_the_saved_one_would(tmp_path: Path) -> None:
    saves = Saves(tmp_path)
    saved = played_game()
    saves.save("My railway", saved)
    loaded = saves.load("My railway")

    for game in (saved, loaded):
        for _ in range(6):
            game.game.month(game.rng)
            game.game.time_passed(0.4)

    assert differences(saved, loaded) == []
    assert loaded.game.finances.cash == saved.game.finances.cash


def test_a_second_train_bought_after_loading_is_numbered_on(tmp_path: Path) -> None:
    saves = Saves(tmp_path)
    saves.save("My railway", played_game())
    loaded = saves.load("My railway")

    train = loaded.game.railway.buy()

    assert train is not None
    assert train.name.endswith(" 2")


def autosaved(saves: Saves, months: int) -> list[str]:
    dates = []
    for month in range(months):
        saved = played_game(months=0)
        saved.clock.months = month
        saves.autosave(saved)
        dates.append(saved.clock.date)
    return dates


def test_autosaves_keep_only_the_newest_few_newest_first(tmp_path: Path) -> None:
    saves = Saves(tmp_path, autosaves=3)

    dates = autosaved(saves, 5)
    kept = [saves.load(f"autosave {n}").clock.date for n in (1, 2, 3)]

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "autosave 1.save",
        "autosave 2.save",
        "autosave 3.save",
    ]
    assert kept == dates[:-4:-1]


def test_autosaves_past_the_number_kept_go_with_the_next_one(tmp_path: Path) -> None:
    autosaved(Saves(tmp_path, autosaves=4), 4)

    autosaved(Saves(tmp_path, autosaves=2), 1)

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "autosave 1.save",
        "autosave 2.save",
    ]


def test_autosaves_leave_named_saves_alone(tmp_path: Path) -> None:
    saves = Saves(tmp_path, autosaves=2)
    saves.save("Keep me", played_game(months=0))

    autosaved(saves, 4)

    assert saves.exists("Keep me")
    assert sorted(info.name for info in saves.listing()) == ["Keep me", "autosave 1", "autosave 2"]


def test_a_milestone_is_written_beside_the_autosave_and_never_moved_down(tmp_path: Path) -> None:
    saves = Saves(tmp_path, autosaves=2)
    saved = played_game(months=0)
    saves.autosave(saved, milestone=milestone_name(saved.title, 1855))

    autosaved(saves, 3)

    names = sorted(info.name for info in saves.listing())
    assert names == ["Test, seed 7 \u2013 1855", "autosave 1", "autosave 2"]
    assert saves.load("Test, seed 7 \u2013 1855").clock.date == saved.clock.date


def test_a_milestone_played_again_gets_a_number_rather_than_writing_over_the_first(
    tmp_path: Path,
) -> None:
    saves = Saves(tmp_path)
    first, again = played_game(months=0), played_game(months=1)
    saves.autosave(first, milestone="Game \u2013 1855")

    saves.autosave(again, milestone="Game \u2013 1855")

    assert saves.load("Game \u2013 1855").clock.date == first.clock.date
    assert saves.load("Game \u2013 1855 (2)").clock.date == again.clock.date


def test_a_games_milestones_are_only_its_own_earliest_first(tmp_path: Path) -> None:
    saves = Saves(tmp_path)
    mine, other = played_game(months=0), played_game(months=0)
    saves.autosave(mine, milestone="Mine \u2013 1855")
    saves.autosave(other, milestone="Other \u2013 1855")
    saves.autosave(mine, milestone="Mine \u2013 1860")
    saves.save("Mine by hand", mine)

    found = milestones_of(saves.listing(), mine.game_id)

    assert [info.name for info in found] == ["Mine \u2013 1855", "Mine \u2013 1860"]


def test_zipped_saves_are_their_files_as_they_are(tmp_path: Path) -> None:
    saves = Saves(tmp_path)
    saves.save("One", played_game(months=0))
    saves.save("Two", played_game(months=0))

    with zipfile.ZipFile(BytesIO(saves.zipped(["One", "Two"]))) as archive:
        contents = {name: archive.read(name) for name in archive.namelist()}

    assert contents == {"One.save": saves.export("One"), "Two.save": saves.export("Two")}


def test_a_milestone_name_cant_be_typed_or_brought_in() -> None:
    name = milestone_name("Poland, seed 7", 1855)

    assert name == "Poland, seed 7 \u2013 1855"
    assert name_problem(name) is not None
    assert imported_name(f"{name}.save", lambda taken: False) == "Poland, seed 7 1855"


def written(tmp_path: Path, name: str, content: bytes) -> Saves:
    tmp_path.joinpath(f"{name}.save").write_bytes(content)
    return Saves(tmp_path)


def header(format_number: int) -> bytes:
    return MAGIC + json.dumps({"format": format_number, "title": "Old"}).encode() + b"\n"


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (header(SAVE_FORMAT + 1) + b"x", f"saved in format {SAVE_FORMAT + 1}"),
        (header(0) + b"x", "saved in format 0"),
        (b"just some text", "is not a Railroads save"),
        (MAGIC + b"{broken\n", "is damaged"),
        (header(SAVE_FORMAT) + b"not compressed", "is damaged"),
    ],
)
def test_a_save_that_cant_be_read_is_refused_with_a_reason(
    tmp_path: Path, content: bytes, message: str
) -> None:
    saves = written(tmp_path, "Old", content)

    with pytest.raises(SaveError, match=message):
        saves.load("Old")


def test_a_save_that_cant_be_read_is_listed_with_its_reason(tmp_path: Path) -> None:
    saves = written(tmp_path, "Old", header(SAVE_FORMAT + 1))

    listing = saves.listing()

    assert [info.name for info in listing] == ["Old"]
    assert listing[0].problem is not None
    assert "can't be loaded" in listing[0].problem


def test_the_listing_shows_what_each_save_holds(tmp_path: Path) -> None:
    saves = Saves(tmp_path)
    saves.save("My railway", played_game())

    (info,) = saves.listing()

    assert (info.name, info.title, info.date, info.problem) == (
        "My railway",
        "Test, seed 7",
        "April 1850",
        None,
    )


@pytest.mark.parametrize(
    ("name", "allowed"),
    [
        ("My railway", True),
        ("Poland (1850) - take 2", True),
        ("", False),
        ("   ", False),
        ("../outside", False),
        ("a/b", False),
        (".hidden", False),
        ("autosave 1", False),
        ("Autosave mine", False),
        ("x" * 41, False),
    ],
)
def test_save_names_must_be_plain_and_not_an_autosave(name: str, allowed: bool) -> None:
    problem = name_problem(name)

    assert (problem is None) == allowed


def test_saving_under_a_refused_name_writes_nothing(tmp_path: Path) -> None:
    saves = Saves(tmp_path)

    with pytest.raises(SaveError):
        saves.save("../outside", played_game(months=0))

    assert list(tmp_path.iterdir()) == []


def test_loading_a_missing_save_says_so(tmp_path: Path) -> None:
    saves = Saves(tmp_path)

    with pytest.raises(SaveError, match="no save called 'Nothing'"):
        saves.load("Nothing")


def test_a_snapshot_in_reused_memory_holds_the_same_game_each_time(tmp_path: Path) -> None:
    saves = Saves(tmp_path)
    memory = ReusedMemory()
    small = played_game(months=1)
    saved = played_game()
    saves.autosave(snapshot(small, memory))
    saves.autosave(snapshot(saved, memory))

    loaded = saves.load("autosave 1")
    plain = bytes(snapshot(saved).data)

    assert differences(saved, loaded) == []
    assert bytes(snapshot(saved, memory).data) == plain


@pytest.mark.parametrize("memory", [None, ReusedMemory()])
def test_a_snapshot_holds_the_game_as_it_was_when_taken(
    tmp_path: Path, memory: ReusedMemory | None
) -> None:
    saves = Saves(tmp_path)
    saved = played_game()
    houses = saved.game.growth.count(BuildingKind.HOUSE)
    before = houses.copy()
    taken = snapshot(saved, memory)

    houses[8, 15] += 5
    saves.autosave(taken)

    assert np.array_equal(saves.load("autosave 1").game.growth.count(BuildingKind.HOUSE), before)


def unpacked(path: Path) -> tuple[bytes, bytes]:
    """A save's header line and its game, uncompressed."""
    _, line, packed = path.read_bytes().split(b"\n", 2)
    return line, zlib.decompress(packed)


def test_an_autosave_written_in_steps_is_the_one_written_at_once(tmp_path: Path) -> None:
    whole, stepped = Saves(tmp_path / "whole"), Saves(tmp_path / "stepped")
    saved = played_game()
    taken = snapshot(saved)
    steps = stepped.autosave_steps(taken, 4096)

    whole.autosave(taken)
    taken_steps = sum(1 for _ in steps)

    assert taken_steps > 1
    assert unpacked(stepped.path("autosave 1")) == unpacked(whole.path("autosave 1"))
    assert differences(saved, stepped.load("autosave 1")) == []


def test_older_autosaves_stay_put_until_the_new_one_is_written(tmp_path: Path) -> None:
    saves = Saves(tmp_path)
    earlier = played_game(months=0)
    saves.autosave(earlier)
    later = played_game()
    steps = saves.autosave_steps(later, 4096)

    next(steps)
    midway = [(info.name, info.date) for info in saves.listing()]
    for _ in steps:
        pass

    assert midway == [("autosave 1", earlier.clock.date)]
    assert saves.load("autosave 1").clock.date == later.clock.date
    assert saves.load("autosave 2").clock.date == earlier.clock.date


def test_a_snapshot_taken_in_steps_takes_a_step_for_each_big_part_and_one_for_the_rest() -> None:
    saved = played_game()
    steps = snapshot_steps(saved)

    taken = sum(1 for _ in steps)

    assert taken == len(saved.game.big_parts()) + 1


def test_a_snapshot_unpickles_as_the_game_a_part_at_a_time() -> None:
    saved = played_game()
    data = bytes(snapshot(saved).data)
    steps = unpickled_steps(data)

    taken = 0
    try:
        while True:
            next(steps)
            taken += 1
    except StopIteration as done:
        loaded = done.value

    assert taken == len(saved.game.big_parts())
    assert differences(saved, loaded) == []


def pickled(value: object) -> bytes:
    out = BytesIO()
    _Pickler(out, protocol=pickle.HIGHEST_PROTOCOL).dump(value)
    return out.getvalue()


def test_a_big_array_of_zeros_is_saved_as_its_shape_alone() -> None:
    blank = np.zeros((300, 400), dtype=np.int64)
    used = blank.copy()
    used[7, 9] = 3

    data = pickled({"blank": blank, "again": blank, "used": used})

    loaded = pickle.loads(data)
    assert len(data) < used.nbytes + 1024
    assert loaded["blank"] is loaded["again"]
    assert loaded["blank"].dtype == np.int64
    assert np.array_equal(loaded["blank"], blank)
    assert np.array_equal(loaded["used"], used)


def test_a_big_array_of_few_values_is_saved_as_their_places_and_loads_bit_for_bit() -> None:
    sparse = np.zeros((300, 400))
    sparse[3, 5], sparse[7, 9], sparse[200, 0] = 2.5, np.nan, -0.0
    dense = np.arange(300 * 400, dtype=np.float64).reshape(300, 400)

    data = pickled({"sparse": sparse, "dense": dense})

    loaded = pickle.loads(data)
    assert len(data) < dense.nbytes + sparse.nbytes // 10
    assert loaded["sparse"].tobytes() == sparse.tobytes()
    assert loaded["dense"].tobytes() == dense.tobytes()


def test_a_save_exported_from_one_folder_loads_after_being_brought_into_another(
    tmp_path: Path,
) -> None:
    there = Saves(tmp_path / "browser")
    here = Saves(tmp_path / "desktop")
    there.save("Warsaw line", played_game())
    data = there.export("Warsaw line")

    name = here.bring_in("Warsaw line.save", data)

    assert name == "Warsaw line"
    assert here.load(name).title == "Test, seed 7"


def test_bringing_in_a_save_whose_name_is_taken_adds_a_number(tmp_path: Path) -> None:
    saves = Saves(tmp_path)
    saves.save("Warsaw line", played_game())
    data = saves.export("Warsaw line")

    names = [saves.bring_in("Warsaw line.save", data) for _ in range(2)]

    assert names == ["Warsaw line (2)", "Warsaw line (3)"]


def test_bringing_in_a_file_that_is_no_save_is_refused(tmp_path: Path) -> None:
    saves = Saves(tmp_path)

    with pytest.raises(SaveError, match="not a Railroads save"):
        saves.bring_in("notes.save", b"shopping list\n")

    assert saves.listing() == []


@pytest.mark.parametrize(
    ("file_name", "expected"),
    [
        ("C:\\Users\\me\\Downloads\\Kraków run.save", "Kraków run"),
        ("autosave 1.save", "Imported autosave 1"),
        ("***.save", "Imported save"),
        ("line: one / two?.save", "two"),
    ],
)
def test_a_brought_in_file_gets_a_save_name_from_its_own(file_name: str, expected: str) -> None:
    name = imported_name(file_name, lambda name: False)

    assert name == expected


def test_a_game_that_cant_be_pickled_raises_a_save_error(monkeypatch: pytest.MonkeyPatch) -> None:
    saved = played_game(1)
    monkeypatch.setattr(saved.game, "big_parts", lambda: [lambda: None])

    with pytest.raises(SaveError, match="couldn't be saved"):
        snapshot(saved)
