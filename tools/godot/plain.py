"""Python values of the game as plain JSON: enums by the name a player reads, cells and other tuples
as lists, dataclasses as objects of their fields, and keys that are not text joined with "|"."""

import math
from collections.abc import Mapping, Set
from dataclasses import fields, is_dataclass
from enum import Enum, IntEnum
from types import FunctionType, MethodType

import numpy as np


class NotPlain(TypeError):
    pass


def key(value: object) -> str:
    if isinstance(value, tuple):
        return "|".join(key(part) for part in value)
    if value is None:
        return ""
    if isinstance(value, IntEnum):
        return value.name.lower()
    if isinstance(value, Enum):
        return str(value.value)
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (str, int, np.integer)):
        return str(value)
    raise NotPlain(f"{type(value).__name__} as a key")


def plain(value: object) -> object:
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, IntEnum):
        return value.name.lower()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        found = float(value)
        return found if math.isfinite(found) else ("inf" if found > 0 else "-inf")
    if isinstance(value, np.ndarray):
        return plain(value.tolist())
    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: plain(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, Mapping):
        return {key(k): plain(v) for k, v in value.items()}
    if isinstance(value, Set):
        found = [plain(v) for v in value]
        return sorted(found, key=str)
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    if isinstance(value, (FunctionType, MethodType, type)):
        raise NotPlain(type(value).__name__)
    raise NotPlain(type(value).__name__)
