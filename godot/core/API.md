# What can be asked of the core and done through it

Whoever needs a name that isn't here writes it in, with what it takes and gives, under the part of the rules
that has to make it; whoever owns that part makes it and takes the ⏳ away. Take the shape from what the Python
window reads. `railcore START --names` lists what is made.

Asked with `Core.ask(name, args)`, done with `Core.act(name, args)`. Every action answers
`{ok, message}`, a price where it has one as `price`; the ones that cost money can be asked first by the
question of the same name with `_quote` after it.

Kinds, goods and needs go by the names the player reads ("bakery", "refined sugar"), as in `data/tables/`.

## The game, the land and what is built (made)

| Name | Takes | Gives |
|---|---|---|
| `game` | | `title`, `date` ("June 1868"), `day`, `month` (0 is January), `year`, `months` since play began, `gone` (how much of this month has, from 0 to 1), `speed`, `speeds`, `paused`, `waiting` (a new year waits for the player's cards) |
| `versions` | | `land`, `built` (what is built and how high it is raised), `railway`, `months` (those whose turn is done): numbers that go up when that changes, to ask every frame and draw again only then |
| `land` | | the whole land once: `name`, `grid` {`kind`, `rows`, `cols`, `km_per_cell`}, `bounds`, `size`, `centres` (x, y of every cell, row by row, in cell units), `corners`, `corner_mates` (for every corner of every cell up to three other cells sharing it, -1 for none), `edge_mates` (for every edge of every cell, from each corner to the next, the cell across it, -1 for none), `edge_normals`, `track_points`, `track_steps` (x, y from a cell's middle), `track_ends`, `layers` {`terrain`, `vegetation`, `temperature`, `height_m`, `relief`, `stream`}, `locked` (or null). `Core.land()` keeps it |
| `land_offers` | | the land for sale around the map, null in a game with none: `bought` (how many lots so far), `price` (of the next one, whichever it is) and `lots`: [{`lot` [q, r], `offered` (false for one only shown, in a gap of the map), `corners` (x, y of its six corners, clockwise from the upper right one), `middle` [x, y], `middle_cell`}], on the game's map, in cell units |
| `land_around` | | the land to draw around the map, null where none is for sale: as `land` gives it, but of all the player's map and every lot of `land_offers`; with `top` and `left`, how many rows above the game's map and columns left of it it begins, `centres` in cell units of the game's map (so below 0 there), and `shown`, for each cell 0 for the player's own land, 1 for that of a lot of `land_offers` and 2 where nothing is to be shown. On the player's map its layers are the game's own, elsewhere the place's as nobody lives there |
| act `buy_land` | `lot` | also gives `moved` [rows, cols], how far down and right every cell of the map lies now, and `middle_cell`, the lot's there. The game goes on on a bigger map: every one of the `versions` but `months` goes up with nothing known of what changed, and cells, places in metres and the numbers of trains' looks from before are no longer right. A port that came with the lot trades from the next month on, in goods it picks as that begins or already when `port`, `cell` or `shares` is asked of it |
| `cell_at` | `x`, `y` in cell units | the cell, or null off the map |
| `around` | `cell`, `steps` | [{`cell`, `away`}], itself first, nearest first |
| `ground` | `cell` | `terrain`, `vegetation`, `temperature`, `height_m`, `relief`, `stream`, `locked` |
| `built` | nothing, `cell` or `cells` | [{`what`: "building", `cell`, `kind`, `space`} or "track" {`ends`, `width`, `bed`, `electric`, `maglev`, `bridge`, `rails`, `guideway`} or "station" {`ends`, `main`} or "annex" {`facility`, `station`, `ends`, `level`, `sand_tower`}] |
| `built_since` | `version`, `but_buildings` (or false) | the cells changed since then, or only those where something else than a building did, or null when that is too long ago: look at all again |
| `land_since` | `version` | the same for where something else grows now, as forests come and go every month: [{`cell`, `vegetation` (its number, as in the layers of `land`)}] |
| `standing` | nothing or `cells` | what the map draws of everything built but track: [{`what`: "building", `cell`, `kind`, `x`, `y` (its middle, in cell units), `facing` (radians, out from the cell's middle), `space`, `lies` ("lying", "standing" or ""), `look` (a number to pick a look by)} or "station" {`station` (its main cell), `level`, `name`} or "annex" {`station`, `facility`, `level`, `sand_tower` (beside an engine shed)}; a stop also `runs` (the angle of its track) and `outermost` (metres from its middle to its outermost track)] |
| `track_lines` | nothing or `cells`, `guideways` | which way every track runs, as trains ride it: [{`cell`, `shape` (cells with the same one look alike), `pieces` [{`ends`, `width` (1, 2 or 4), `bed`, `electric`, `wired_on` (past which ends wires go on), `open` (which ends nothing joins), `stops` (what stands across the rails at each: "sleepers", "rails", "guideway" or "" for nothing), `lifted`, `over` (how many tracks on rails lie under a guideway), `paths` [[x, y, up, …] in metres from the cell's middle, the piece's own tracks first, from right to left of the way from its first end to its second, then what branches off]}]}] |
| `rails_since` | `version` | on squares, where the railway lies on small squares of its own (seven to a cell's side; `land` gives `fine`): the small squares it changed in since a version of it, which `versions` gives as `rails`, or null when that is too far back. There the cells of `track_lines`, `track_quote`, `way_found`, `lay_track` and `planned` track are small squares, [row, col] among them, each of `track_lines` with `x`, `y`, its middle in cells of the map; `station_quote`, `build_station` and `move_station` take the small square the station's trains stop in as `cell`, and answer with `station`, the cell of the map it is the station of then; `standing` gives a station's `stop`. |
| `bridges` | | every bridge from the foot of one slope to the other: [{`cells`, `bridge`, `width`, `flyover` (whether any of it goes over other track), `high` (metres), `line` (x, y, … in metres on the map), `level`, `level_to` (how far along it lies level), `foot_to`}] |
| `why_not` | `things`, written as `built` gives them | for each, why it can't be built, or null |
| act `pause` | `paused`, or nothing to switch | |
| act `speed` | `speed` | leaves the pause as it is |

## The streets of towns

What the map draws between the buildings of towns and villages, as the previous game has it: their roads, what fills the
empty sixths of their cells, and everything that stands there or goes along the roads. It follows from what is built and
from the boards, so nothing of it is kept in a save. In C++ `streets/`; its rules are in `data/tables/streets.json`.

| Name | Takes | Gives |
|---|---|---|
| `streets` | `rows`, `cols` ([from, to], without `to` itself; all of the map unless given), `viewer` (the way round the map is looked at from, 45 unless given), `ground` (true for no more than the first four) | everything on the cells of that block, as lists of numbers: `cells`, `edges`, `spokes`, `grounds`, `things`, `trees`, `fences`, `fences_on_track`, `planks`, told below. A block of 16 by 16 cells takes under a millisecond |
| `streets_since` | `version`: one of `versions.built`, `age`: what `streets_age` gave then | the cells of which `streets` may give something else now, or null where that is too long ago or the streets came to another age since: then all of them. They may come to it while nothing is built: at that version it stays null without the `age` until something is |
| `streets_age` | | `age`, 0 to 6, by which who and what is about changes, and `motoring`, whether the streets of towns are asphalt |

Ways are in degrees round from east through south. Side k of a cell faces 60 k degrees, as the k-th of `edge_normals`, and
runs from the corner at 60 k - 30 to the one at 60 k + 30. Places are in metres on the map.

- `cells`: the row and column of every cell with something to lay on its ground. For each of them six numbers, side 0 first:
  `edges`, what runs along the side (0 nothing, 1 a dirt track, 2 setts, 3 a street of setts, 4 asphalt, and 8 more where a
  minor river crosses it, in the middle of the side: a paved road runs over that on a stone bridge, and a dirt track fords it,
  stopping at both banks with the river running through); `spokes`, what leaves the corner between side k and side k + 1
  away from the cell, numbered alike but without the 8; `grounds`, what the sixth inside side k is laid with (0 the land's own
  ground, 1 a lawn, 2 paving).
- `things`: under the name of each model, a kind and its look ("well_0"), three numbers for each that stands there: x, y and
  the way it faces or goes. All that is laid out in gardens, parks, squares and markets, with the lengths of fence along the
  roads and between two gardens, which run across the way they face; who and what goes along the roads and waits there; lamps
  ("lamp_gas_0", "lamp_swan_0", "lamp_arc_0", "lamp_slim_0"), their arms reaching the way they face; and at level crossings
  what closes the road ("crossing_gates_0", "crossing_booms_0", "crossing_halves_0", and "crossing_cross_0" on a dirt track),
  facing away from the track, and the hut of who minds it ("hut_gates_0", "hut_booms_0", "hut_halves_0"). A gardener's barrow is
  "garden_barrow_0", as "barrow_0" is a coster's. What would stand on the bed of track, or under it on a bridge, is left out, of
  a fence every length that comes onto it.
- `trees`: under the name of each kind three numbers for each: x, y and a number from 0 up to 1 to pick its look by, the
  number times how many looks there are.
- `fences`: along the sides of buildings, inside the road there, five numbers for each: row, column, side, style (its place in
  `fences.STYLES` of the table) and gate (0 for none, else 1 and the place of the building's rarity in `rarity.TIERS`).
  `fences_on_track` has one more for each: which of the five lengths it is built of would stand on the bed of track, so that it
  stops short there, added up: 1 the one at its end at 60 k - 30 and 2 the one at the other, 4 and 8 those next to these and
  16 the middle one. Where quadruple track runs along the side that is all five.
- `planks`: what lies between the rails where a road crosses them, or where track runs along the middle of one, a strip each of six
  numbers: x and y of its middle, the way the track runs, how far from its middle the outermost track lies, how far along
  the track the strip reaches either way, and of what it is (1 planks, 2 slabs of concrete, 3 rubber). Where track of another
  width runs on from the middle of the road there is a strip for each.

A thing belongs to the cell it is laid out for, and what goes along a road or crosses it to the first, by row and then by
column, of the two cells beside it, so blocks side by side give all of the map once.

## Money, companies and shares

| Name | Takes | Gives |
|---|---|---|
| `money` | | `cash`, `month` and `last_month`: money in (above 0) and out by what it was for |
| `books` | `months`: 1, 3 or 12 (12 unless given) | every period that long so far, oldest first, the running one last: [{`year`, `index` from 0 in its year, `books`}] |
| `boards` | | the cards of supply and demand: `year` they stand for, `choosing` (the year the game waits to begin until `confirm_cards`, else null), `era`, `era_since`, `wagons`, `lowest_supply`, `next_era` {`era`, `level`, `text`} or null, and `supply` and `demand`, each {`picks_left`, `can_confirm`, `cards`: [{`tile`, `level`, `picked` (how many times), `can_pick`, `step` and `adds` ("+7% supply"), `price` (times its base now), `before` and `then` (before and after it is picked, `then` null where it can't be), `line`, `goods`, `marks`: [{`level`, `adds`, `perks`: [{`kind`, `text`}]}], on supply `puts_up` (how many buildings the next level puts up) and `odds` {kind: percent, 0 for those that can't come up on this map now}, on demand `opens` {`level`, `need`, `text`, `next`} or null and `unlocks` [{`level`, `text`}]}]} |
| `prices` | `year`, or nothing for now | for every good, `price` (what a unit sells for) and `freight` (what carrying one to a building that takes it earns) |
| `price_history` | | every year so far, oldest first: [{`year`, `era`, `tiles`: {tile: {`supply`, `demand`, `made`, `wanted`, `price`}}}] |
| `open` | | what can be bought and built now: `engines`, `bridges`, `electric`, `maglev`, `quadruple`, `mixed_cars`, `wagons` (the generation), `era` |
| act `pick_card`, `unpick_card` | `board` ("supply" or "demand"), `tile` | only while `choosing` |
| act `confirm_cards` | | the year begins; refused while a card can still be picked |
| `bar` | | what the bar along the top shows: `date`, `day`, `month_name`, `year`, `era`, `era_since`, `lowest_supply`, `paused`, `speed`, `speeds`, `cash`, `month`, `last_month`, `worth` {`cash`, `shares`, `stations`, `track`, `trains`}, `goal` {`difficulty`, `target`, `met`, `reached`, `bankrupt`, `months_left`, `news`: [{`title`, `text`, `bad`, `ends_game`}]}, `title`. Time stands still while there is unread news |
| act `read_news` | | the player has read the first of `goal.news` |
| `headlines` | | what history brought as this month began: [{`date`, `title`, `story`, `changes`, `big`}] |
| `worth_history` | | what the company was worth as each month began: [{`year`, `month` (0 is January), `worth`}] |
| `years` | | every year of the map's history, the one under way last as it stands: [{`year`, `playing` (false for those before play), `stations`, `population`, `delivered`: {good: cars}}] |
| `shares` | | `company`, `lots` (how many are traded at once), `owned`: every kind of building in a cell the player has any of |
| `shares` | `cell` | the same for each kind of building there, owned or not |
| act `buy_shares`, `sell_shares` | `cell`, `kind`, `shares` | |
| act `reserve_goods` | `cell`, `kind`, `on` | their goods wait at the stations for the player's trains alone |
| act `tutorial_money` | `amount`, below 0 to take it back | what a step of the tutorial gives the player to do it with, in the books as "tutorial" (`Tutorial._begin`) |

## Goods, buildings and stations

In C++ `game.module<Trade>()` (`trade/trade.hpp`) keeps what each station holds (`store`) and is asked for
(`demand`), its town (`town_of`, `same_town`), what goods earn there, the ports and the shares; `trade/making.hpp`
says what one building makes of given goods and how satisfied it is.

A `flow` is {`good`, `amount` (held now, or still wanted), `most` (what the buildings around could make or want in a
month), `car` (what a car carries), `average` (a month's, over the last three), `last` (last month's), `room` (what the
station can hold), `met` (true for a need)}. `tools/godot/asked/` reads the same answers from the Python game.

| Name | Takes | Gives |
|---|---|---|
| `station` | `station` | the station's window, or null where none stands: `name`, `level`, `most_level`, `joined`, `town`, `town_shared_with`, `gives`, `gathers`, `cars`, `storage_adds`, `storage_price`, `upgrade_price`, `move_price`, `platforms_left`, `upkeep`, `facilities`, `shed` (as `station_places`), `trains` [{`id`, `name`}], `hands_to` [{`kind`, `count`, `points`, `each`}], `supply` and `demand` [flow], `traffic` [{`good`, `supply` (flow), `needs` [{`need` (flow), `took`}], and how much went each way as [last month, a month on average over the last three]: `took`, `came`, `unloaded`, `stored`, `at_once`, `handed`, `loaded`}] |
| `stations` | | every station for the lists and the maps: [{`cell`, `at` (x, y of its middle), `name`, `level`, `cars`, `supply` [flow], `demand` [flow]}] |
| `marks` | `good` | where a good is wanted and comes from: [{`cell` (a station's), `wanted`, `comes`}] a month |
| `moved` | `station` | what went through it month by month, the one under way first, then the last three, the latest first: [{`unloaded`, `loaded`, `at_once`, `handed`}], each {good: amount}, what the buildings around took added up over their needs. The tutorial sees by it what a train has just brought |
| `cell` | `cell` | what a cell's window shows: `title`, `land` (one line), `points` [{`name`, `here`, `nearby`}], `buildings` [{`kind`, `count`, `percent` (0 up, past 1 with bonus goods; null before their first month of trade), `mood` ("unsatisfied", "short", "content", "thriving", or "-" where `percent` is null), `unsatisfied`, `miracle`, `explained` (why it is as satisfied as it is), `got`, `gave`, `bonus` [{`good`, `done`, `wanted`, of `got` also `weight`}], `stock` [{`good`, `amount`}], `work` {`good`, `done`, `wanted`} or null, `makes` [good], `needs` [{`good`, `amount`}], `recipes` [{`inputs`, `outputs`, `boosts`: [{`good`, `amount`, `done`, `wanted`, `instead`, `unsold`, `held`}]}], `formulas` [[{`inputs`, `outputs`: [[amount, good]], `note`, `coming`}]]}], `others` [line], `handed` [{`good`, `to`, `amount`}] (where what the buildings here made went last month, the most first)}. What is `got`, `gave`, `done` and so on is last month's, `amount` this year's. As `hex_rows.describe` gives it |
| `goods_map` | | every good last month: [{`good`, `made`, `left` (over), `wanted`, `short`}] (`goods_map.goods_totals`) |
| `good_map` | `good` | where: `most_made`, `most_left`, `most_wanted`, `most_short`, each the five first [{`cell`, `kind`, `need` or null, `amount`}], and `tops` {`made`, `left`, `wanted`, `short`}: the most in one cell; for the goods lens also `cells` [cell] with the four figures as flat lists `made`, `left`, `wanted`, `short` |
| `good_in_cell` | `cell`, `good` | `makers` [{`kind`, `made`, `left`}], `buyers` [{`kind`, `need`, `wanted`, `got`}], `nearby` [{`need`, `got`, `nearby`}] (`goods_map.cell_good`) |
| `port` | `cell` | a port's window: `cell`, `kind`, `gives` and `takes` [{`good`, `tier`, `picked`, `amount`, `last` (or null)}], `landed` {good: amount}, `ships` [{`good`, `to_cell`, `held`, `room`}], `most_ships`, `ship_wagons`, `controlled`, `can_pick`, `pick_choices` [{`good`, `tier`}], `ship_choices` [good], `target_cells` |
| act `pick_port_good` | `cell`, `good`, `tier` ("" for none) | what the player's mega port gives besides; refused, it keeps what it gave |
| act `ship_goods` | `cell`, `good`, `to` (a port's cell, or null to stop) | |
| `satisfaction` | nothing or `cell` | for the satisfaction lens, every cell that traded last month: [{`cell`, `share` (how satisfied its buildings are in all, 0 up and past 1 with bonus goods), `mood` (as in `cell`), `starving` (some of them got and gave nothing)}]; of one cell the same alone, or null where nothing traded |
| `towns` | | for the towns lens: [{`town` (its number, by which it has its colour), `cells`, `passengers` (a month)}] |
| `supply_lines` | `cell` | the lines between a cell's buildings and the places they traded with last month (`supply_lines.py`), none where nothing stands: [{`brings` (goods came along it, else they went), `goods` (what lies on it, the most first), `goods_at` (how far along it they lie, from 0 at `from`), `from` and `to` {`cell`, `x`, `y` (cell units), `kind` (of the building there, or null at a station)}}] |

## Building and clearing

The player's stations, in C++ `game.module<Works>().stations()` (`building/stations.hpp`): name, level, storage,
reach, platforms left, facilities, shed. `Works::about(station)` is the part of a station's window that is theirs.

| Name | Takes | Gives |
|---|---|---|
| `station_places` | | every station: [{`cell`, `name`, `level`, `platforms`, `gives`, `gathers`}] |
| `station_places` | `station` | one: also `most_level`, `storage`, `storage_price`, `upgrade_price`, `platforms_left`, `upkeep`, `facilities` {each: `built`, `price`}, `shed` {`cell`, `level`, `price`} or null |
| act `upgrade_station`, `add_storage`, `upgrade_shed` | `station` | |
| act `put_up_facility`, `close_facility` | `station`, `facility` | one standing in the station itself or by its shed |
| `building_choices` | | what the build menu needs: `station` (its price), `facilities` {those standing on the map: price}, `electric`, `maglev`, `quadruple` (open now), `quadruple_era`, `bridges` [{`bridge`, `name`, `open`, `from` (what opens it), `tracks`, `electric`, `maglev`, `over_track`}], `anger`, `anger_each` (what a building moved adds), `dearer` (how many times its price moving a building costs), `cools_to` and `cools_in` (what it falls to next, and on 1 January of which year) |
| `track_quote` | `from`, `to`, `width` ("single" unless given), `electric`, `maglev`, `bridge` (or none for the cheapest) | a quote, with `cells` (how many track is laid in), `way` (every cell), `pieces` (as `built` gives track, with `laid`: it lies there already), `turns` [{`cell`, `ends`}: stations it turns] |
| `way_found` | as `track_quote`, `ms` | looks for the way of that track for so many milliseconds and says whether that is over: until it is, ask again each frame, and then `track_quote`, `planned` and `lay_track` answer at once |
| `station_quote` | `cell` | a quote for a station built there or moved there, with the `ends` it would have unless turned |
| `platform_quote` | `cell` | the same for a platform |
| `facility_quote` | `station`, `facility`, `cell` | the same; `facility_price` comes on top of `price` |
| `bulldoze_quote` | `cell`, `only_track`, on squares `small` | a quote; on squares `small` is the small square pointed at: where the railway lies on it only that is taken, its track or the station whose platform it is, and the buildings of the cell elsewhere |
| `station_preview` | `cell` | what a station built there would have in its first month, joined to another (`station_trade.preview`): `gathers` and `short` [{`good`, `amount`}] (`good` a need for what is short), the most first, `reached` [{`kind`, `count`, `points` (their name), `each`}], and `counted`, false where a station stands already: then it is what that one gathered last month (before its first, what was left over around it) and what the last month left wanting there. The month is tried on the buildings around and takes less than a millisecond, so it can be asked wherever the pointer goes |
| `planned` | `what` ("track", "station", "platform" or "facility") and what its quote takes, `ends` (or none) | how it would stand: `lines` as `track_lines` (with `guideways` true for those of a maglev), `standing` as `standing` and `bridges` as `bridges`, of what would change alone; null where it can't go |
| `reach` | `cell`, `all` | how far the station there reaches, or one built there would, with `all` among all the others: cells it alone `hands_out` to, `shared` by several, of `others`, those it only `gathers` from, the whole `ring` it gathers in, and the `stations`' own |
| `wires` | | where wires hang: `lines` a piece of track each, `cell`, `ends`, `electric`, `stops` (whether no track like it goes on from either end) and its `line` (x, y, up … in metres on the map), stations' and engine sheds' own track among them; `gaps` where wires end while plain track goes on: `cell`, `ends`, the `share` of the piece's length and `at` (x, y, up) |
| `contents` | `cell` | what stands in a cell in a few words each, `built` ["farm x3", "double electric track on a stone bridge"], how many sixths of it have `room` for more, and `bonus` {kind: [need]}: what each kind of building there takes though it can do without |
| `takers` | `cell`, `kind` (only what the buildings of that kind there make, if given) | who takes what the buildings there make once it goes by itself: `cells` with a building needing any of it within its reach, and `ring`, every cell the furthest-going of it reaches; both empty where nobody does |
| act `lay_track` | as `track_quote` | |
| act `build_station` | `cell`, `ends` (or none) | |
| act `move_station`, `add_platform` | `station`, `cell`, `ends` (or none) | |
| act `add_facility` | `station`, `facility`, `cell`, `ends` (or none) | one standing on the map |
| act `bulldoze` | `cell`, `only_track` | |

A quote is {`price` or null, `site`: how much of it clears the cell, `problem`: why not, in the middle of a sentence for a
station or a facility, `moved`: buildings moved aside or taken down, `leaving`: which [{`cell`, `kind`}], `angering`: how many of them anger people, `affordable`}.

## Trains and schedules

In C++ `game.module<Trains>()` (`trains/trains.hpp`) keeps the trains, their schedules (`schedules.hpp`), how they load
(`calls.hpp`), the ways over the track (`network.hpp`) and the signals (`signals.hpp`). `tools/godot/trains_apart.py`,
`trains_told.py` and `asks_apart.py` compare them with the Python game's.

A train and a schedule go by their `id`, a stop and a car by their number from 0. `carries` is [{`goods`, `cars`}]: how
many cars for one good or for any of up to three.

| Name | Takes | Gives |
|---|---|---|
| `trains` | | `trains`: [{`id`, `title`, `engine`, `look` (which of its engine's looks it wears, 0 its own), `category` ("express", "local", "cargo" or ""), `schedule`, `schedule_title`, `doing` (one line: where it runs to or why it stands), `stuck`, `cars` [car], `last_round` (what it earned, or null), `tonnes`, `most_tonnes`, `calls_cells`, `resale`, `upgrades` {engine: price}}], and `upgrade_all` {engine: {`trains`, `price`, `least`}}. A car is {`good`, `goods` (of a car for several, else []), `load`, `capacity`, `tonnes`, `dining`, `gathering` [[good, held, needed]] while it waits for enough of one, `waited_for`, `stays`} |
| `train` | `train` | one: `id`, `title`, `label` (the player's own name for it or ""), `engine`, `look`, `category`, `schedule`, `schedule_title`, `status`, `warning`, `running`, `first`, `takes_up_later`, `onward` (the next stop's name), `cars` (each with its `worth` there), `tonnes`, `most_tonnes`, `speed_share`, `full_speed_share`, `resale`, `ride` {`cells`, `cargo`, `fuel`, `loaded`, `loaded_cars`, `empty`, `empty_cars`, `net`} or null, `upkeep` {`stations`, `track`, `crews`}, `current_stop` (or -1), `stops` [{`cell`, `name`, `onward`, `refuel_only`, `cars` (carries), `locked`}] |
| `schedules` | | [{`id`, `title`, `problem`, `trains`, `stops`, `carries`, `last_rounds` (or null)}] |
| `schedule` | `schedule`, `generation` (of the cars to be added, 0 the newest) | `id`, `title`, `label`, `problem`, `by_hand` (refuelling), `tank`, `engine` (its weakest), `trains` [id], `most_cars`, `places`, `generation` (the newest), `stops`: [{`cell`, `name`, `onward`, `before`, `refuel_only`, `auto`, `warning`, `cars` [{`goods`, `generation`, `capacity`, `tonnes`, `waits`}], `tonnes`, `taken` [{`engine`, `cars`}], `last_ride` (or null), `supplies` [flow], `offers` [{`flow`, `waiting`, `gathered`, `by_train`, `goes_back`, `wanted`, `monthly_want`, `pay`, `tonnes`, `mixes`}], `wants` [{`flow`, `left`}]}] |
| `engines` | | `on_sale` [engine], `newest` [{`kind`, `engines`}] (the two newest of each line), `wagon_era` |
| `trains_drawn` | `x`, `y`, `width`, `height`, `turned`, `middles`, `turned_round` | what of the trains out on the track shows in a part of the map, all in metres, its sides turned by so many radians from east and south, as the camera sees it: `looks`, the numbers of the looks seen, and `at`, for each the transforms of its engines or cars, twelve floats each as a MultiMesh takes them, on the rails; `middles` says for each look how far ahead of its origin its model has its middle, `turned_round` whether that of a unit's last car is built facing back. `known`: how many looks there are so far. `engines` and `fronts` for the smoke: each engine's look, then where it stands, its way and how far it has run, seven floats each |
| `train_looks` | `from` | the looks from that number on, of all the trains there are: [{`part` ("engine", "tender", "unit", "tail" or "car"), `length`, and of a car `good`, `generation`, `full`, and if it runs in its engine's look `engine`, `look` and `place` ("first", "middle" or "last"), else `engine`, `look` ("general_jupiter"), `title`, `index`, `chimney` [along, up] or null}] |
| `train_at` | `x`, `y`, `slack` | the id of the train shown there, in metres, or null; `TrainsOnMap.train_at(pixel)` asks it for a point of the window |
| `train_parts` | `train` | the parts of a train shown when `trains_drawn` was last asked, from its front back, six floats each: the x, the height and the y of its middle in metres, the way it runs (x, y) and half its length; empty while none of it shows |
| `train_place` | `train` | where its front is, [x, y] in metres, or null while it stands in a station; `--follow=ID` keeps the camera on it |
| `train_sounds` | | what was heard of the trains since it was last asked: [{`sound` ("whistle" of one setting off or "clink" of one paid), `x`, `y` (in metres)}] |
| `signals` | `version` (-1 for all) | the signals beside the track that stand otherwise than when `versions.railway` was that: `count`, how many numbers there are, `changed`, the numbers of these, `masts`, five floats each: x, y and height of the foot in metres and the way trains passing it run, and `guided`, 1 at a guideway, 0 beside rails and -1 for one gone, whose number is free. A signal keeps its number while it stands |
| `signals_clear` | | whether each number shows clear, 0 or 1 |
| `would_stand` | `schedule`, `engine` | why a train behind it couldn't run the schedule, or "" |
| `route` | `schedule` or `train` | what the paper map shows: `runs` [[x, y, …] in cell units], `running` [{`at`, `facing`}], `standing` [{`cell`, `trains`}] |
| act `new_schedule` | | also gives `schedule` |
| act `settle_schedule` | `schedule` | what a page of it, or of a train of it, does each time it asks: plans anew what the track changed |
| act `rename_schedule` | `schedule`, `label` ("" for its stations' name) | |
| act `delete_schedule` | `schedule` | refused while trains run it |
| act `join_schedule` | `train`, `schedule` | after its round |
| act `hold_schedule` | `schedule`, or "" to let go | its trains wait at their stops while the player changes it |
| act `set_refuelling` | `schedule`, `by_hand` | |
| act `add_stop` | `schedule`, `cell` | |
| act `remove_stop` | `schedule`, `stop` | |
| act `move_stop` | `schedule`, `from`, `to`, `dragged` (rather than moved past its neighbour by an arrow) | |
| act `set_refuel_only` | `schedule`, `stop`, `on` | |
| act `add_car` | `schedule`, `stop`, `good`, `generation` (0 the newest) | |
| act `copy_car`, `remove_car` | `schedule`, `stop`, `car` | |
| act `move_car` | `schedule`, `stop`, `from`, `to` | |
| act `clear_cars` | `schedule`, `stop` | |
| act `take_too`, `take_off` | `schedule`, `stop`, `car`, `good` | a car for one good more or less |
| act `wait_for_car` | `schedule`, `stop`, `car`, `on` | |
| act `wait_for_all` | `schedule`, `stop`, `on` | |
| act `buy_train` | `engine`, `schedule` | also gives `train` |
| act `sell_trains` | `trains` | |
| act `go_first` | `train` | |
| act `rename_train` | `train`, `label` ("" for its own name) | |
| act `swap_engine` | `trains`, `engine` | as many as the cash allows |
| act `swap_all_engines` | `engine` | every train of its line with an older one |

## How the map grows

| Name | Takes | Gives |
|---|---|---|
| `month_changes` | | what the last month built and took down near the player's stations, or null for nothing: `date`, `months` (how many since play began), `stations` [{`station` (its cell), `name`, `changes` {kind: how many more, below 0 fewer}, `cells` where that was}] and `built`, those that came up there [{`cell`, `kind`, `count`, `stood` (how many of the kind stood in the cell before them)}] |
| `growth` | | for the growth window, counted over the whole map, so ask again only once something is built or a month is over: `lines` [{`kind` (the first of a line of buildings), `standing` (all kinds of the line), `per_year` (new ones at most), `best` (the likeliest cell) or null, `why_none` or null, `other_ways` [text]}], `one_offs` [{`kind`, `chance` (in a year it may come up), `when`, `why_none` or null}] |
| `growth_lens` | `kind` | for the growth lens: `cells` where one more of the kind may come up and `chances`, a float each, the chance in a year, `top`, the highest of them, and `missing`, the cells whose land suits it but where none can come up now |
| `growth_here` | `cell`, `kind` | what may come up in a cell, for its details: `picked`, of the kind if one is given, {`kind`, `chance` in a year, `reasons` why none, `one_more` (what one more makes with those around) or null}, `likeliest` [{`kind`, `chance`}], the likeliest first, `blocked` [{`kind`, `why`}] whose land suits it but that can't come up now, `home`, the chance of a new home, or null where the land rules homes out |

A game's saves are the windows' own (`game/windows/saves.gd`): what `save()` writes, with a line about it ahead.
