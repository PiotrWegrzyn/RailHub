import numpy as np
import pytest

from railroads.ui import sound
from railroads.ui.sound import CUES, Sound, heard_on_screen
from railroads.ui.sounds import MAKERS, PEAK, RATE


class FakeOutput:
    def __init__(self) -> None:
        self.sounds: dict[str, np.ndarray] = {}
        self.played: list[tuple[str, float, float, float]] = []
        self.volume = 0.0

    def ready(self) -> bool:
        return True

    def knows(self, name: str) -> bool:
        return name in self.sounds

    def add(self, name: str, samples: np.ndarray) -> None:
        self.sounds[name] = samples

    def play(self, name: str, gain: float, pan: float, rate: float) -> None:
        self.played.append((name, gain, pan, rate))

    def set_volume(self, volume: float) -> None:
        self.volume = volume


@pytest.fixture
def heard(tmp_path, monkeypatch) -> tuple[Sound, FakeOutput]:
    monkeypatch.setattr(sound, "PREFERENCES", tmp_path / "sound.json")
    output = FakeOutput()
    monkeypatch.setattr(sound, "DesktopOutput", lambda: output)
    played = Sound()
    played.start()
    return played, output


def on_screen(x: float, y: float) -> tuple[float, float]:
    return x, y


@pytest.mark.parametrize("name", sorted(MAKERS))
def test_every_sound_is_short_soft_and_finite(name):
    samples = MAKERS[name]()

    assert samples.dtype == np.float32
    assert 0 < len(samples) <= 2 * RATE
    assert np.isfinite(samples).all()
    assert np.abs(samples).max() == pytest.approx(PEAK, abs=1e-3)


def test_every_sound_made_has_a_cue():
    assert set(MAKERS) == set(CUES)


def test_nothing_sounds_before_start():
    played = Sound()

    played.play("press")

    assert not played.on


def test_a_sound_plays_once_within_its_cue(heard):
    played, output = heard

    played.play("whistle")
    played.play("whistle")

    assert [name for name, *_ in output.played] == ["whistle"]


def test_a_muted_game_plays_nothing(heard):
    played, output = heard
    played.set(muted=True)

    played.play("station")

    assert output.played == []
    assert output.volume == 0.0


def test_a_sound_off_screen_is_not_heard(heard):
    played, output = heard
    played.hear_from(heard_on_screen(on_screen, (0, 0), (100, 100), 1.0))

    played.play("grow", at=(150.0, 50.0))

    assert output.played == []


def test_a_sound_on_screen_is_heard_from_its_side(heard):
    played, output = heard
    played.hear_from(heard_on_screen(on_screen, (0, 0), (100, 100), 0.5))

    played.play("grow", at=(90.0, 50.0))

    [(name, gain, pan, _)] = output.played
    assert name == "grow"
    assert gain == pytest.approx(CUES["grow"].level * 0.5)
    assert pan > 0


def test_a_sound_with_a_place_is_not_heard_once_the_map_is_gone(heard):
    played, output = heard
    played.hear_from(heard_on_screen(on_screen, (0, 0), (100, 100), 1.0))
    played.next_frame(5)

    played.play("grow", at=(50.0, 50.0))

    assert output.played == []


def test_the_volume_is_kept_for_the_next_game(heard):
    played, _ = heard
    played.set(volume=0.8, muted=True)

    again = Sound()
    again.start()

    assert again.volume == pytest.approx(0.8)
    assert again.muted
