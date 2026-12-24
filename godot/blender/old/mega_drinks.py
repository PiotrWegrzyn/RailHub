"""The mega distillery: its people stand in their yard, not on the roofs the old picture painted them over."""

from __future__ import annotations

from old import crafts_kit as kit

from railroads.ui.pixel.art import mega_drinks


def _still(kind: str, what: dict) -> None:
    what["still"] = True


kit.changed(mega_drinks._still_people, turn=_still)
