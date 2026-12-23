"""What shares of every building fetch, by how satisfied it was, and what the player owns."""

import numpy as np

from railroads.saves import SavedGame


def note(saved: SavedGame) -> object:
    growth = saved.game.growth
    found = {}
    for kind, counts in growth.counts.items():
        for row, col in np.argwhere(counts > 0).tolist():
            cell = (row, col)
            flat = row * growth.grid.cols + col
            last, coming = growth.ledger.last_year(kind, flat), growth.ledger.forecast(kind, flat)
            found[f"{kind.value} {row}|{col}"] = [
                growth.owners.lot_price(cell, kind),
                int(growth.owners.shares(kind)[cell]),
                growth.owners.sellable(cell, kind),
                None if last is None else last.yours,
                None if coming is None else coming.output,
            ]
    return found
