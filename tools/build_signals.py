"""Draw the signals beside the track (railroads.ui.pixel.art.signals) into
src/railroads/ui/pixel/signals.png, with signals.json saying where each picture is and the point it
is drawn from. They are drawn once, as fine as the map is seen up close, and shrunk for every other
zoom as the game shows them (railroads.ui.pixel.signal_pictures).

Run with: uv run python tools/build_signals.py
"""

import json

from railroads.ui.pixel.art.signals import drawn_sheet
from railroads.ui.pixel.signal_pictures import SIGNALS_INDEX, SIGNALS_PNG


def main() -> None:
    sheet, places = drawn_sheet()
    sheet.save(SIGNALS_PNG, optimize=True)
    rows = [f' "{name}": {json.dumps(place)}' for name, place in places.items()]
    SIGNALS_INDEX.write_text("{\n" + ",\n".join(rows) + "\n}\n")
    print(f"wrote {SIGNALS_PNG.name}: {len(places)} pictures, {sheet.width} by {sheet.height}")


if __name__ == "__main__":
    main()
