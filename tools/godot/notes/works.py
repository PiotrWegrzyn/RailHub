"""What the buildings of each kind in each cell got, made and hold, and how satisfied they are."""

import numpy as np

from railroads.saves import SavedGame


def note(saved: SavedGame) -> object:
    growth = saved.game.growth
    trade, cols = growth.last_trade, growth.grid.cols
    found: dict[str, dict[str, object]] = {}
    places = {}
    for kind in trade.got:
        at = np.flatnonzero(growth.counts[kind].ravel()[trade.cells])
        satisfied = trade.share((kind,), np.nan)
        places[kind] = [
            found.setdefault(f"{kind.value}|{cell // cols}|{cell % cols}", {})
            for cell in trade.cells[at].tolist()
        ]
        for place, share in zip(places[kind], satisfied[at].tolist(), strict=True):
            if not np.isnan(share):
                place["satisfied"] = share
        places[kind] = list(zip(at.tolist(), places[kind], strict=True))
    for (kind, need), (received, wanted) in trade.goods_got.items():
        for at, place in places[kind]:
            if received[at] or wanted[at]:
                place.setdefault("got", {})[need.value] = [float(received[at]), float(wanted[at])]
    for (kind, good), (given, _) in trade.goods_gave.items():
        left = trade.goods_left[(kind, good)]
        for at, place in places[kind]:
            if given[at] or left[at]:
                place.setdefault("gave", {})[good.value] = [float(given[at]), float(left[at])]
    for (kind, need), stock in growth.economy.stock.items():
        for at, place in places.get(kind, []):
            if held := float(stock[trade.cells[at]]):
                place.setdefault("stock", {})[need.value] = held
    return found
