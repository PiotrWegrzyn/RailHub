"""The windows' questions, each answered for a saved game of the Python version."""

from collections.abc import Callable
from typing import Any

from asked import company, station
from asked.base import Asked

type Answers = dict[str, Any]

QUESTIONS: dict[str, Callable[[Asked], Answers]] = {
    **company.QUESTIONS,
    **station.QUESTIONS,
}

__all__ = ["QUESTIONS", "Asked"]
