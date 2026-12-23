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
| `game` | | `title`, `date` ("June 1868"), `day`, `month` (0 is January), `year`, `months` since play began, `speed`, `speeds`, `paused`, `waiting` (a new year waits for the player's cards) |
| `versions` | | `land`, `built`, `railway`, `months`: numbers that go up when that changes, to ask every frame and draw again only then |
| `land` | | the whole land once: `name`, `grid` {`kind`, `rows`, `cols`, `km_per_cell`}, `bounds`, `size`, `centres` (x, y of every cell, row by row, in cell units), `corners`, `edge_normals`, `track_points`, `track_steps` (x, y from a cell's middle), `track_ends`, `layers` {`terrain`, `vegetation`, `temperature`, `height_m`, `relief`, `stream`}, `locked` (or null). `Core.land()` keeps it |
| `cell_at` | `x`, `y` in cell units | the cell, or null off the map |
| `around` | `cell`, `steps` | [{`cell`, `away`}], itself first, nearest first |
| `ground` | `cell` | `terrain`, `vegetation`, `temperature`, `height_m`, `relief`, `stream`, `locked` |
| `built` | nothing, `cell` or `cells` | [{`what`: "building", `cell`, `kind`, `space`} or "track" {`ends`, `width`, `bed`, `electric`, `maglev`, `bridge`, `rails`, `guideway`} or "station" {`ends`, `main`} or "annex" {`facility`, `station`, `ends`, `level`, `sand_tower`}] |
| `built_since` | `version` | the cells changed since then, or null when that is too long ago: look at all again |
| `why_not` | `things`, written as `built` gives them | for each, why it can't be built, or null |
| act `pause` | `paused`, or nothing to switch | |
| act `speed` | `speed` | also starts the clock |

## Money, companies and shares

| Name | Takes | Gives |
|---|---|---|
| `money` | | `cash`, `month` and `last_month`: money in (above 0) and out by what it was for |
| `books` | `months`: 1, 3 or 12 (12 unless given) | every period that long so far, oldest first, the running one last: [{`year`, `index` from 0 in its year, `books`}] |
| `boards` | | the cards of supply and demand: `year` they stand for, `choosing` (the year the game waits to begin until `confirm_cards`, else null), `era`, `era_since`, `wagons`, `lowest_supply`, `next_era` {`era`, `level`, `text`} or null, and `supply` and `demand`, each {`picks_left`, `can_confirm`, `cards`: [{`tile`, `level`, `picked` (how many times), `can_pick`, `step` and `adds` ("+7% supply"), `price` (times its base now), `before` and `then` (before and after it is picked, `then` null where it can't be), `line`, `goods`, `marks`: [{`level`, `adds`, `perks`: [{`kind`, `text`}]}], on supply `odds` {kind: percent, before the land has its say}, on demand `opens` {`level`, `need`, `text`, `next`} or null and `unlocks` [{`level`, `text`}]}]} |
| `prices` | `year`, or nothing for now | for every good, `price` (what a unit sells for) and `freight` (what carrying one to a building that takes it earns) |
| `price_history` | | every year so far, oldest first: [{`year`, `era`, `tiles`: {tile: {`supply`, `demand`, `made`, `wanted`, `price`}}}] |
| `open` | | what can be bought and built now: `engines`, `bridges`, `electric`, `maglev`, `quadruple`, `mixed_cars`, `wagons` (the generation), `era` |
| act `pick_card`, `unpick_card` | `board` ("supply" or "demand"), `tile` | only while `choosing` |
| act `confirm_cards` | | the year begins; refused while a card can still be picked |

## Goods, buildings and stations

## Building and clearing

The player's stations, in C++ `game.module<Works>().stations()` (`building/stations.hpp`): name, level, storage,
reach, platforms left, facilities, shed. `Works::about(station)` is the part of a station's window that is theirs.

| Name | Takes | Gives |
|---|---|---|
| `station_places` | | every station: [{`cell`, `name`, `level`, `platforms`, `gives`, `gathers`}] |
| `station_places` | `station` | one: also `most_level`, `storage`, `storage_price`, `upgrade_price`, `platforms_left`, `upkeep`, `facilities` {each: `built`, `price`}, `shed` {`cell`, `level`, `price`} or null |
| act `upgrade_station`, `add_storage`, `upgrade_shed` | `station` | |
| act `put_up_facility`, `close_facility` | `station`, `facility` | one standing in the station itself or by its shed |

## Trains and schedules
