"""What the buildings around a station want, need by need: how much more of it they take this
month; hovering one shows how much they want a month and what a unit earns."""

from collections.abc import Callable

from imgui_bundle import imgui

from railroads.sim.demand import DemandRecord, StationDemand
from railroads.sim.goods import FITS, HANDED_OUT, TRAVELLERS, WIRED, Good, Need, freight_of
from railroads.sim.grids import Cell
from railroads.sim.railway import Railway
from railroads.ui.theme import ICON_SIZE, good_icon
from railroads.words import dollars

# The room a need takes on draw_demand_line besides its amount, and kept at the line's end for how
# many more there are than fit.
LINE_NEED = ICON_SIZE + 10.0
LINE_MORE = 28.0

# What a unit of a good delivered at a station earns now.
type Pay = Callable[[Good], float]


def freight_now(railway: Railway, good: Good) -> float:
    """What carrying a unit of a good earns at today's prices, wherever it goes."""
    return freight_of(good) * railway.price_factor(good)


def pay_at(railway: Railway, station: Cell) -> Pay:
    """What a unit of each good earns at a station today: its freight, with the station's
    facilities."""
    return lambda good: freight_now(railway, good) * railway.facility_pay(station, good)


def pay_text(pay: float) -> str:
    """What a unit pays, to the cent while under a hundred dollars."""
    return dollars(pay, cents=pay < 100)


def draw_demand_line(demand: StationDemand, pay: Pay) -> None:
    """What the buildings around a station still take this month, on one line: the need taken
    most of first, each as its icon and the amount left; those that don't fit counted at the end
    and listed on hover."""
    wanted = wants_in_order(demand)
    if not wanted:
        imgui.align_text_to_frame_padding()
        imgui.text_disabled("none")
        return
    room = imgui.get_content_region_avail().x
    used = 0.0
    for number, (need, record) in enumerate(wanted):
        width = LINE_NEED + imgui.calc_text_size(f"{record.left:.0f}").x
        last = number == len(wanted) - 1
        if used + width > room - (0 if last else LINE_MORE):
            imgui.same_line(0, 4)
            imgui.align_text_to_frame_padding()
            imgui.text_disabled(f"+{len(wanted) - number}")
            if imgui.is_item_hovered():
                imgui.begin_tooltip()
                for other, left in wanted[number:]:
                    imgui.text(f"{other.value}: takes {left.left:.0f} more")
                imgui.end_tooltip()
            return
        if number:
            imgui.same_line(0, 6)
        imgui.begin_group()
        imgui.align_text_to_frame_padding()
        good_icon(need)
        imgui.same_line(0, 2)
        imgui.text(f"{record.left:.0f}")
        imgui.end_group()
        if imgui.is_item_hovered():
            demand_tooltip(demand, need, record, pay)
        used += width + 6


def wants_in_order(demand: StationDemand) -> list[tuple[Need, DemandRecord]]:
    """The needs the buildings round a station want, the one they still take most of first."""
    wanted = [(need, demand.record(need)) for need in Need if demand.capacity.get(need, 0) > 0]
    return sorted(wanted, key=lambda pair: -pair[1].left)


def needs_of(demand: StationDemand, goods: list[Good]) -> list[Need]:
    """The needs, categories and all, the buildings round a station have that these goods meet,
    in the order of the first good meeting each."""
    met = [
        need for good in goods for need in demand.meets(good) if demand.capacity.get(need, 0) > 0
    ]
    return list(dict.fromkeys(met))


TRAVELLER_NEEDS = frozenset(Need(good.value) for good in TRAVELLERS)


def demand_lines(need: Need, pay: Pay) -> list[str]:
    """What a unit delivered for a need earns, good by good. Passengers and mail
    pay theirs only up to as many as the buildings around send a month, and buildings take the
    most valuable goods first."""
    if need in TRAVELLER_NEEDS:
        good = FITS[need][0]
        return [f"Each one getting off earns {pay_text(pay(good))} while more are wanted"]
    lines = ["Each unit earns its freight; buildings take the most valuable first:"]
    lines.extend(
        f"  {good.value} {pay_text(pay(good))}" for good in HANDED_OUT[need] if good not in WIRED
    )
    return lines


def demand_tooltip(demand: StationDemand, need: Need, record: DemandRecord, pay: Pay) -> None:
    """How much of a need the buildings around a station want a month, how much more they take
    this month and what a unit delivered for it earns."""
    imgui.begin_tooltip()
    imgui.text(f"{need.value}: takes {record.left:.0f} more this month, of {record.capacity:.0f}")
    for line in demand_lines(need, pay):
        imgui.text(line)
    last = demand.last_month.get(need)
    if last is not None:
        imgui.text_disabled(f"Last month they took {last.met:.0f} of {last.capacity:.0f}")
    imgui.end_tooltip()
