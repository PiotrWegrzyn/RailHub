"""The food plant's name board, which spells real words."""

from __future__ import annotations

import numpy as np
from old import crafts_kit as kit

from railroads.ui.pixel.art import food_works


def _board(p, face, s0, s1, z0, z1, board, letters) -> None:
    left, right = kit.spot(*face.at(s0 + 0.3, z0, 0.1)), kit.spot(*face.at(s1 - 0.3, z0, 0.1))
    room = np.array([0.0, 0.0, z1 - z0])
    text = "FRUIT & VEGETABLE CANNERY"
    kit.made(kit.word(left + room * 0.2, right + room * 0.2, room * 0.6, text, letters, 0.19))


kit.changed(food_works._name_board, leave=lambda kind, what: kind == "strip", add=_board)
