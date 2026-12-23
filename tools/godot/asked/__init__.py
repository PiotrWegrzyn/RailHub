"""The windows' questions, each answered for a saved game of the Python version."""

from collections.abc import Callable
from typing import Any

from asked import company
from asked.base import Asked

type Answers = dict[str, Any]

QUESTIONS: dict[str, Callable[[Asked], Answers]] = {
    **company.QUESTIONS,
}

__all__ = ["QUESTIONS", "Asked"]
