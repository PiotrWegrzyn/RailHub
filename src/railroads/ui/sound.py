"""The game's sound: play(name) wherever something is heard, and the player's volume and mute,
kept between games.

In a browser the page's Web Audio plays it (web/index.html makes its AudioContext on the first
click or key, as browsers let a page sound only after one); on a computer miniaudio, mixing the
sounds playing in numpy. Each sound is made (railroads.ui.sounds) the first time it plays. A
sound with a place on the map is heard only while that place is on screen, quieter zoomed out,
and from the side it is on; and none plays more often than its cue allows, so ten times the
speed never becomes a din. Nothing sounds until start() is called, which only the game itself
does (railroads.ui.cli), so tests and the setup of a game stay silent."""

import atexit
import json
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np

from railroads.saves import user_data_dir
from railroads.ui.sounds import MAKERS, RATE, Samples

IN_BROWSER = sys.platform == "emscripten"
# The volume a player starts with: on, but quiet.
START_VOLUME = 0.35
# Where a computer keeps the player's volume, and the key a browser keeps it under.
PREFERENCES = user_data_dir() / "sound.json"
STORAGE_KEY = "railhub-sound"
# How many sounds may play at once; a sound past that waits for none and is left out.
MOST_VOICES = 8
# How many frames a listener (hear_from) set on a frame is heard on: the map sets one each frame
# it is drawn, so once it is not, sounds with a place go quiet.
LISTENER_FRAMES = 2

type Point = tuple[float, float]


@dataclass(frozen=True)
class Cue:
    """How a sound is played: how loud, at least how many seconds apart, and by how much its
    pitch may stray each time it plays, so a sound heard often is never quite the same."""

    level: float
    every: float
    stray: float = 0.0


CUES: dict[str, Cue] = {
    "open": Cue(0.45, 0.05, 0.03),
    "close": Cue(0.3, 0.05, 0.03),
    "press": Cue(0.3, 0.04, 0.05),
    "track": Cue(0.55, 0.1, 0.04),
    "station": Cue(0.45, 0.5),
    "bulldoze": Cue(0.6, 0.12, 0.06),
    "grow": Cue(0.35, 0.6, 0.15),
    "whistle": Cue(0.3, 1.5, 0.04),
    "clink": Cue(0.3, 0.3, 0.05),
}


class Listener(Protocol):
    def __call__(self, x: float, y: float) -> tuple[float, float] | None:
        """How loud a sound at this point of the map is heard, between 0 and 1, and from which
        side, -1 left to 1 right; None while the point is off screen."""
        ...


class Output(Protocol):
    def ready(self) -> bool: ...

    def knows(self, name: str) -> bool: ...

    def add(self, name: str, samples: Samples) -> None: ...

    def play(self, name: str, gain: float, pan: float, rate: float) -> None: ...

    def set_volume(self, volume: float) -> None: ...


class WebOutput:
    """The page's Web Audio: an AudioBuffer for each sound, played through a gain and a panner
    into one master gain the volume sets."""

    def __init__(self) -> None:
        self._buffers: dict[str, Any] = {}
        self._master: Any = None
        self._context: Any = None
        self._volume = 0.0

    def _audio(self) -> Any:
        import js

        context = getattr(js, "railroadsAudio", None)
        if context is None or context.state != "running":
            return None
        if self._context is None or context != self._context:
            self._context, self._buffers = context, {}
            self._master = context.createGain()
            self._master.gain.value = self._volume
            self._master.connect(context.destination)
        return context

    def ready(self) -> bool:
        return self._audio() is not None

    def knows(self, name: str) -> bool:
        return name in self._buffers

    def add(self, name: str, samples: Samples) -> None:
        import js

        context = self._audio()
        if context is None:
            return
        address = int(samples.__array_interface__["data"][0])
        copy = js.pyodide._module.HEAPU8.slice(address, address + samples.nbytes)
        buffer = context.createBuffer(1, len(samples), RATE)
        buffer.getChannelData(0).set(js.Float32Array.new(copy.buffer))
        self._buffers[name] = buffer

    def play(self, name: str, gain: float, pan: float, rate: float) -> None:
        context = self._audio()
        buffer = self._buffers.get(name)
        if context is None or buffer is None:
            return
        source = context.createBufferSource()
        source.buffer = buffer
        source.playbackRate.value = rate
        loudness = context.createGain()
        loudness.gain.value = gain
        panner = context.createStereoPanner()
        panner.pan.value = pan
        source.connect(loudness)
        loudness.connect(panner)
        panner.connect(self._master)
        source.start()

    def set_volume(self, volume: float) -> None:
        self._volume = volume
        if self._master is not None:
            self._master.gain.value = volume


@dataclass
class _Voice:
    left: Samples
    right: Samples
    at: int = 0


class DesktopOutput:
    """miniaudio's playback device, fed by a generator mixing the sounds playing in numpy on
    miniaudio's own thread; opened the first time a sound plays."""

    def __init__(self) -> None:
        self._sounds: dict[str, Samples] = {}
        self._voices: list[_Voice] = []
        self._lock = threading.Lock()
        self._volume = 0.0
        self._device: Any = None
        self._failed = False

    def ready(self) -> bool:
        if self._device is None and not self._failed:
            try:
                import miniaudio

                device = miniaudio.PlaybackDevice(
                    output_format=miniaudio.SampleFormat.FLOAT32,
                    nchannels=2,
                    sample_rate=RATE,
                    app_name="RailHub",
                )
                stream = self._mixed()
                next(stream)
                device.start(stream)
                atexit.register(device.close)
                self._device = device
            except Exception:  # noqa: BLE001 - no sound device leaves the game silent
                self._failed = True
        return self._device is not None

    def knows(self, name: str) -> bool:
        return name in self._sounds

    def add(self, name: str, samples: Samples) -> None:
        self._sounds[name] = samples

    def play(self, name: str, gain: float, pan: float, rate: float) -> None:
        samples = self._sounds.get(name)
        if samples is None:
            return
        if rate != 1.0:
            length = int(len(samples) / rate)
            samples = np.interp(np.arange(length) * rate, np.arange(len(samples)), samples).astype(
                np.float32
            )
        angle = (pan + 1) * np.pi / 4
        voice = _Voice(samples * gain * np.cos(angle), samples * gain * np.sin(angle))
        with self._lock:
            self._voices.append(voice)

    def set_volume(self, volume: float) -> None:
        self._volume = volume

    def _mixed(self) -> Any:
        frames = yield b""
        while True:
            out = np.zeros((frames, 2), np.float32)
            with self._lock:
                for voice in self._voices:
                    left = voice.left[voice.at : voice.at + frames]
                    out[: len(left), 0] += left
                    out[: len(left), 1] += voice.right[voice.at : voice.at + frames]
                    voice.at += frames
                self._voices = [v for v in self._voices if v.at < len(v.left)]
            out *= self._volume
            np.clip(out, -1.0, 1.0, out=out)
            frames = yield out.tobytes()


class Sound:
    """What the game hears and the player's volume and mute."""

    def __init__(self) -> None:
        self.volume = START_VOLUME
        self.muted = False
        self._output: Output | None = None
        # Each sound made so far, kept to hand to a new output.
        self._made: dict[str, Samples] = {}
        self._last: dict[str, float] = {}
        self._listener: Listener | None = None
        self._listener_frame = -LISTENER_FRAMES
        self._frame = 0
        self._playing: list[float] = []
        self._rng = np.random.default_rng()

    @property
    def on(self) -> bool:
        """Whether the game is heard at all: started and not muted."""
        return self._output is not None and not self.muted and self.volume > 0

    def start(self) -> None:
        """Lets the game be heard, with the volume the player last chose."""
        self._output = WebOutput() if IN_BROWSER else DesktopOutput()
        self.volume, self.muted = _read_preferences()
        self._output.set_volume(self._heard_volume())

    def next_frame(self, frame: int) -> None:
        self._frame = frame

    def hear_from(self, listener: Listener | None) -> None:
        """Sets what places on the map are heard from for this frame (Listener)."""
        self._listener = listener
        self._listener_frame = self._frame

    def heard_at(self, at: Point) -> tuple[float, float] | None:
        """How loud and from which side a sound at this point is heard, or None if it isn't."""
        if self._listener is None or self._frame - self._listener_frame >= LISTENER_FRAMES:
            return None
        return self._listener(*at)

    def play(self, name: str, volume: float = 1.0, at: Point | None = None) -> None:
        """Plays a sound of CUES, `volume` times its level, heard from `at` on the map if given."""
        output = self._output
        if output is None or self.muted or self.volume <= 0:
            return
        cue = CUES[name]
        now = time.monotonic()
        if now - self._last.get(name, -1e9) < cue.every:
            return
        pan = 0.0
        if at is not None:
            heard = self.heard_at(at)
            if heard is None:
                return
            loudness, pan = heard
            volume *= loudness
        self._playing = [end for end in self._playing if end > now]
        if len(self._playing) >= MOST_VOICES or volume <= 0 or not output.ready():
            return
        if not output.knows(name):
            if name not in self._made:
                self._made[name] = MAKERS[name]()
            output.add(name, self._made[name])
        self._last[name] = now
        rate = 1.0 + cue.stray * float(self._rng.uniform(-1.0, 1.0))
        output.play(name, cue.level * volume, pan, rate)
        self._playing.append(now + 1.0)

    def set(self, volume: float | None = None, muted: bool | None = None) -> None:
        """Changes the player's volume or mute, and keeps it for the next game."""
        if volume is not None:
            self.volume = min(1.0, max(0.0, volume))
        if muted is not None:
            self.muted = muted
        if self._output is not None:
            self._output.set_volume(self._heard_volume())
            _write_preferences(self.volume, self.muted)

    def _heard_volume(self) -> float:
        return 0.0 if self.muted else self.volume


def _read_preferences() -> tuple[float, bool]:
    try:
        text = _stored()
        if text:
            kept = json.loads(text)
            return float(kept.get("volume", START_VOLUME)), bool(kept.get("muted", False))
    except OSError, ValueError, TypeError, AttributeError:
        pass
    return START_VOLUME, False


def _stored() -> str | None:
    if IN_BROWSER:
        import js

        value = js.localStorage.getItem(STORAGE_KEY)
        return None if value is None else str(value)
    return PREFERENCES.read_text() if PREFERENCES.exists() else None


def _write_preferences(volume: float, muted: bool) -> None:
    text = json.dumps({"volume": round(volume, 3), "muted": muted})
    try:
        if IN_BROWSER:
            import js

            js.localStorage.setItem(STORAGE_KEY, text)
        else:
            PREFERENCES.parent.mkdir(parents=True, exist_ok=True)
            PREFERENCES.write_text(text)
    except OSError, AttributeError:
        pass


SOUND = Sound()


def play(name: str, volume: float = 1.0, at: Point | None = None) -> None:
    """Plays a sound of CUES (Sound.play)."""
    SOUND.play(name, volume, at)


def heard_on_screen(
    to_screen: Callable[[float, float], tuple[float, float]],
    low: Point,
    high: Point,
    loudness: float,
) -> Listener:
    """A listener for a view of the map that puts points on screen with `to_screen`, showing the
    screen between `low` and `high`, heard `loudness` loud: points off it are not heard, and the
    rest from their side of it."""
    middle, half = (low[0] + high[0]) / 2, max(1.0, (high[0] - low[0]) / 2)

    def heard(x: float, y: float) -> tuple[float, float] | None:
        sx, sy = to_screen(x, y)
        if not (low[0] <= sx <= high[0] and low[1] <= sy <= high[1]):
            return None
        return loudness, 0.7 * (sx - middle) / half

    return heard
