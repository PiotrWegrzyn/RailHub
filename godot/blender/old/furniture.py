"""The furniture makers: a pantechnicon whose dark panels are its own and no way into it, and sawdust lying on the ground."""

from __future__ import annotations

from old import crafts_kit as kit

from railroads.ui.pixel.art import furniture


def _shut(kind: str, what: dict) -> None:
    what["shut"] = True


kit.changed(furniture._fur_van, turn=_shut)
