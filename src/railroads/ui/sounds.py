"""The game's sounds, made here from their physics rather than recorded: struck wood, metal and
bells ring at a few frequencies of their own that die away (modal synthesis), steam whistles are
pipes with breath in them, and thuds are low noise. Every sound is the game's own work, given
away as CC0 like the rest of RailHub's sounds (CREDITS.md), and nothing has to be downloaded:
the game makes each one the first time it plays it, in a few milliseconds.

Each maker returns mono samples at RATE between -1 and 1, soft and warm, in the mood of a model
railway in a living room: wood and brass, never beeps."""

from collections.abc import Callable, Sequence

import numpy as np
import numpy.typing as npt

type Samples = npt.NDArray[np.float32]

RATE = 44_100
# The loudest sample of every sound, before its level (railroads.ui.sound.CUES).
PEAK = 0.9
# How long a sound fades out over at its end, so none ends in a click.
TAIL_S = 0.01


def _time(seconds: float) -> npt.NDArray[np.float64]:
    return np.arange(int(seconds * RATE)) / RATE


def _rng(name: str) -> np.random.Generator:
    return np.random.default_rng(sum(name.encode()))


def _modes(
    t: npt.NDArray[np.float64],
    modes: Sequence[tuple[float, float, float]],
    pitch: float = 1.0,
) -> npt.NDArray[np.float64]:
    """Something struck at t=0 ringing at each mode's frequency, with its loudness and the
    seconds it takes to die to a third."""
    out = np.zeros_like(t)
    for freq, loud, decay in modes:
        out += loud * np.sin(2 * np.pi * freq * pitch * t) * np.exp(-t / decay)
    return out


def _band(n: int, rng: np.random.Generator, low: float, high: float) -> npt.NDArray[np.float64]:
    """White noise with only the frequencies between `low` and `high`, softly edged."""
    spectrum = np.fft.rfft(rng.standard_normal(n))
    freqs = np.fft.rfftfreq(n, 1 / RATE)
    middle, width = (low + high) / 2, max(1.0, (high - low) / 2)
    spectrum *= np.exp(-(((freqs - middle) / width) ** 4))
    noise = np.fft.irfft(spectrum, n)
    return noise / (np.abs(noise).max() + 1e-9)


def _softened(samples: npt.NDArray[np.float64], above: float) -> npt.NDArray[np.float64]:
    """Takes the edge off the frequencies above `above`, as a cloth over a speaker would."""
    spectrum = np.fft.rfft(samples)
    freqs = np.fft.rfftfreq(len(samples), 1 / RATE)
    spectrum /= np.sqrt(1 + (freqs / above) ** 4)
    return np.fft.irfft(spectrum, len(samples))


def _at(t: npt.NDArray[np.float64], start: float) -> npt.NDArray[np.float64]:
    """Time from `start` on, zero before it."""
    return np.maximum(t - start, 0.0)


def _strike(
    t: npt.NDArray[np.float64],
    start: float,
    modes: Sequence[tuple[float, float, float]],
    pitch: float = 1.0,
) -> npt.NDArray[np.float64]:
    return np.where(t >= start, _modes(_at(t, start), modes, pitch), 0.0)


def _finished(samples: npt.NDArray[np.float64]) -> Samples:
    tail = min(len(samples), int(TAIL_S * RATE))
    samples = samples.copy()
    samples[-tail:] *= np.linspace(1.0, 0.0, tail)
    samples -= samples.mean()
    return (samples * PEAK / (np.abs(samples).max() + 1e-9)).astype(np.float32)


# A block of hard wood knocked by another: the panel of a cabinet in the control room.
WOOD = ((880.0, 1.0, 0.018), (1650.0, 0.55, 0.011), (2950.0, 0.3, 0.007), (215.0, 0.45, 0.028))


def wood_click(pitch: float = 1.0, seconds: float = 0.12) -> Callable[[], Samples]:
    def made() -> Samples:
        t = _time(seconds)
        rng = _rng(f"wood{pitch}")
        knock = _modes(t, WOOD, pitch)
        contact = _band(len(t), rng, 1800, 5200) * np.exp(-t / 0.003) * 0.35
        return _finished(_softened(knock + contact, 6000))

    return made


def hammer() -> Samples:
    """A small hammer tapping a spike into a sleeper twice: a ring of steel over a dull knock."""
    t = _time(0.5)
    steel = ((1870.0, 1.0, 0.085), (4310.0, 0.4, 0.045), (6650.0, 0.18, 0.025))
    sleeper = ((310.0, 0.9, 0.03), (720.0, 0.4, 0.015))
    rng = _rng("hammer")
    out = np.zeros_like(t)
    for start, loud, pitch in ((0.0, 1.0, 1.0), (0.17, 0.75, 1.03)):
        out += loud * (_strike(t, start, steel, pitch) * 0.55 + _strike(t, start, sleeper, pitch))
        out += (
            loud
            * 0.25
            * _band(len(t), rng, 2500, 7000)
            * np.exp(-_at(t, start) / 0.002)
            * (t >= start)
        )
    return _finished(_softened(out, 7000))


def station_bell() -> Samples:
    """A brass handbell on a platform rung twice, its overtones those of a bell: a hum an octave
    down, a minor third, a fifth and the octave, the high ones dying first."""
    t = _time(1.7)
    prime = 740.0
    partials = (
        (0.5, 0.3, 1.5),
        (1.0, 1.0, 1.1),
        (1.2, 0.45, 0.9),
        (1.5, 0.3, 0.7),
        (2.0, 0.35, 0.5),
        (2.5, 0.16, 0.35),
        (2.67, 0.12, 0.3),
    )
    modes = [(prime * ratio, loud, decay) for ratio, loud, decay in partials]
    out = _strike(t, 0.0, modes) + 0.8 * _strike(t, 0.34, modes, 1.002)
    return _finished(_softened(out, 5000))


def thud() -> Samples:
    """Something heavy coming down on earth, with a little rubble after it."""
    t = _time(0.6)
    rng = _rng("thud")
    pitch = 55.0 + 45.0 * np.exp(-t / 0.05)
    body = np.sin(2 * np.pi * np.cumsum(pitch) / RATE) * np.exp(-t / 0.16)
    earth = _band(len(t), rng, 40, 420) * np.exp(-t / 0.1) * 0.8
    rubble = np.zeros_like(t)
    for start in np.sort(rng.uniform(0.05, 0.42, 12)):
        grain = _band(len(t), rng, 700, 2200) * np.exp(-_at(t, start) / 0.008) * (t >= start)
        rubble += grain * 0.22 * np.exp(-start / 0.2)
    return _finished(_softened(body + earth + rubble, 3000))


def settle() -> Samples:
    """A little wooden house set down on the layout: a soft, low tock."""
    t = _time(0.14)
    modes = ((520.0, 1.0, 0.024), (1190.0, 0.4, 0.013), (240.0, 0.7, 0.04))
    rng = _rng("settle")
    contact = _band(len(t), rng, 900, 3000) * np.exp(-t / 0.002) * 0.2
    return _finished(_softened(_modes(t, modes) + contact, 3500))


def whistle() -> Samples:
    """A small steam whistle of two pipes a major third apart: it scoops up to its note as the
    steam comes, breathes while it sounds and dies away as the valve shuts."""
    seconds, attack, release = 0.85, 0.07, 0.2
    t = _time(seconds)
    rng = _rng("whistle")
    envelope = np.minimum(1.0, t / attack) ** 2 * np.clip((seconds - t) / release, 0.0, 1.0)
    scoop = 1.0 - 0.06 * np.exp(-t / 0.05)
    vibrato = 1.0 + 0.003 * np.sin(2 * np.pi * 5.5 * t)
    out = np.zeros_like(t)
    for note, loud in ((587.0, 1.0), (740.0, 0.8)):
        phase = 2 * np.pi * np.cumsum(note * scoop * vibrato) / RATE
        for harmonic, part in ((1, 1.0), (2, 0.3), (3, 0.1), (4, 0.04)):
            out += loud * part * np.sin(harmonic * phase)
        out += loud * 0.35 * _band(len(t), rng, note - 40, note + 40)
    hiss = _band(len(t), rng, 2000, 6500) * 0.08 * (0.4 + 0.6 * np.exp(-t / 0.15))
    return _finished(_softened((out + hiss) * envelope, 4500))


def coins() -> Samples:
    """A few coins dropped into a cash box: small bright rings, the first the loudest."""
    t = _time(0.45)
    rng = _rng("coins")
    out = np.zeros_like(t)
    drops = ((0.0, 1.0, 2093.0), (0.07, 0.65, 2480.0), (0.135, 0.35, 2290.0))
    for start, loud, base in drops:
        modes = ((base, 1.0, 0.11), (base * 1.69, 0.5, 0.07), (base * 2.51, 0.25, 0.045))
        out += loud * _strike(t, start, modes)
        out += (
            loud
            * 0.2
            * _band(len(t), rng, 4000, 9000)
            * np.exp(-_at(t, start) / 0.0015)
            * (t >= start)
        )
    return _finished(_softened(out, 8000))


MAKERS: dict[str, Callable[[], Samples]] = {
    "open": wood_click(1.0),
    "close": wood_click(0.8, 0.14),
    "press": wood_click(1.3, 0.08),
    "track": hammer,
    "station": station_bell,
    "bulldoze": thud,
    "grow": settle,
    "whistle": whistle,
    "clink": coins,
}
