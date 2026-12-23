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
| `bar` | | what the bar along the top shows: `date`, `day`, `month_name`, `year`, `era`, `era_since`, `lowest_supply`, `paused`, `speed`, `speeds`, `cash`, `month`, `last_month`, `worth` {`cash`, `shares`, `stations`, `track`, `trains`}, `goal` {`difficulty`, `target`, `met`, `reached`, `bankrupt`, `months_left`, `news`: [{`title`, `text`, `bad`, `ends_game`}]}, `title`. Time stands still while there is unread news |
| act `read_news` | | the player has read the first of `goal.news` |
| `headlines` | | what history brought as this month began: [{`date`, `title`, `story`, `changes`, `big`}] |
| `worth_history` | | what the company was worth as each month began: [{`year`, `month`, `worth`}] |
| `years` | | every year so far: [{`year`, `stations`, `population`, `delivered`: {good: cars}}] |
| `shares` | | `company`, `lots` (how many are traded at once), `owned`: every kind of building in a cell the player has any of |
| `shares` | `cell` | the same for each kind of building there, owned or not |
| act `buy_shares`, `sell_shares` | `cell`, `kind`, `shares` | |
| act `reserve_goods` | `cell`, `kind`, `on` | their goods wait at the stations for the player's trains alone |

## Goods, buildings and stations

In C++ `game.module<Trade>()` (`trade/trade.hpp`) keeps what each station holds (`store`) and is asked for
(`demand`), its town (`town_of`, `same_town`), what goods earn there, the ports and the shares; `trade/making.hpp`
says what one building makes of given goods and how satisfied it is.

## Building and clearing

The player's stations, in C++ `game.module<Works>().stations()` (`building/stations.hpp`): name, level, storage,
reach, platforms left, facilities, shed. `Works::about(station)` is the part of a station's window that is theirs.

| Name | Takes | Gives |
|---|---|---|
| `station_places` | | every station: [{`cell`, `name`, `level`, `platforms`, `gives`, `gathers`}] |
| `station_places` | `station` | one: also `most_level`, `storage`, `storage_price`, `upgrade_price`, `platforms_left`, `upkeep`, `facilities` {each: `built`, `price`}, `shed` {`cell`, `level`, `price`} or null |
| act `upgrade_station`, `add_storage`, `upgrade_shed` | `station` | |
| act `put_up_facility`, `close_facility` | `station`, `facility` | one standing in the station itself or by its shed |
| `building_choices` | | what the build menu needs: `station` (its price), `facilities` {those standing on the map: price}, `electric`, `maglev`, `quadruple` (open now), `quadruple_era`, `bridges` [{`bridge`, `name`, `open`, `from` (what opens it), `tracks`, `electric`, `maglev`, `over_track`}], `anger`, `dearer` (how many times its price moving a building costs) |
| `track_quote` | `from`, `to`, `width` ("single" unless given), `electric`, `maglev`, `bridge` (or none for the cheapest) | a quote, with `cells` (how many track is laid in), `way` (every cell), `pieces` (as `built` gives track, with `laid`: it lies there already), `turns` [{`cell`, `ends`}: stations it turns] |
| `station_quote` | `cell` | a quote for a station built there or moved there, with the `ends` it would have unless turned |
| `platform_quote` | `cell` | the same for a platform |
| `facility_quote` | `station`, `facility`, `cell` | the same; `facility_price` comes on top of `price` |
| `bulldoze_quote` | `cell`, `only_track` | a quote |
| act `lay_track` | as `track_quote` | |
| act `build_station` | `cell`, `ends` (or none) | |
| act `move_station`, `add_platform` | `station`, `cell`, `ends` (or none) | |
| act `add_facility` | `station`, `facility`, `cell`, `ends` (or none) | one standing on the map |
| act `bulldoze` | `cell`, `only_track` | |

A quote is {`price` or null, `site`: how much of it clears the cell, `problem`: why not, in the middle of a sentence for a
station or a facility, `moved`: buildings moved aside or taken down, `angering`: how many of them anger people, `affordable`}.

## Trains and schedules
