import numpy as np
import numpy.typing as npt

from railroads.sim.grids import FloatArray


def fractal_noise(
    x: FloatArray, y: FloatArray, seed: int, feature_size: float, octaves: int = 4
) -> FloatArray:
    """Smooth random values between 0 and 1 at the given points: blobs about `feature_size`
    across, with finer and fainter detail layered on top. A point gets the same value whatever
    other points are asked for with it, so maps of neighbouring places join up."""
    total = np.zeros(np.shape(x))
    weight, amplitude, size = 0.0, 1.0, feature_size
    for octave in range(octaves):
        total += amplitude * _value_noise(x / size, y / size, seed + octave)
        weight += amplitude
        amplitude /= 2
        size /= 2
    return total / weight


def _value_noise(u: FloatArray, v: FloatArray, seed: int) -> FloatArray:
    i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    fu, fv = _smoothstep(u - i), _smoothstep(v - j)
    top = _lattice(i, j, seed) * (1 - fu) + _lattice(i + 1, j, seed) * fu
    bottom = _lattice(i, j + 1, seed) * (1 - fu) + _lattice(i + 1, j + 1, seed) * fu
    return top * (1 - fv) + bottom * fv


def _lattice(i: npt.NDArray[np.int64], j: npt.NDArray[np.int64], seed: int) -> FloatArray:
    """A random value between 0 and 1 for each whole point, the same every time it is asked
    for."""
    h = (
        i.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)
        ^ j.astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F)
        ^ np.uint64(seed * 0x165667B19E3779F9 % 2**64)
    )
    h ^= h >> np.uint64(31)
    h *= np.uint64(0xBF58476D1CE4E5B9)
    h ^= h >> np.uint64(29)
    return (h >> np.uint64(11)).astype(np.float64) / float(2**53)


def _smoothstep(t: FloatArray) -> FloatArray:
    return t * t * (3 - 2 * t)
