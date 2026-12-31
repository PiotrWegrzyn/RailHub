# Railroads

A mechanics-first railroad tycoon game.

The map grows as a cellular automaton, a mix of two known models:

- **White–Engelen constrained cellular automaton** (land-use models of cities): every hex is a
  cell holding buildings of many kinds, and each month a building comes up in it by the land's
  suitability, what draws it nearby and what keeps it away (`railroads.sim.breeding`), with
  chance on top. How much of each kind the world adds is set from outside the cells, by the supply
  and demand tiles.
- **Sugarscape** (agents living off a resource on a grid): goods are the resource. Producers
  make them every month and hand them out to the buildings up to six cells away (eight by wire),
  less the further they go, and trains carry them further. What arrives decides how satisfied buildings are, and so
  whether they breed or starve.

Play it in the browser at https://piotrwegrzyn.github.io/RailHub/, or download it for macOS,
Windows or Linux from the [latest release](https://github.com/PiotrWegrzyn/RailHub/releases/latest).

On a Mac (Apple Silicon, macOS 14 or newer):
1. Download `RailHub-macOS.zip` and open it (Safari unpacks it for you), then drag RailHub to
   Applications.
2. RailHub isn't from the App Store, so macOS blocks it at first. Open Terminal (in
   Applications, Utilities), paste this line and press Return:
   ```bash
   xattr -dr com.apple.quarantine /Applications/RailHub.app
   ```
3. Double-click RailHub. From then on it opens like any other app.

Run the game from the source:

```bash
uv run railroads
```

It opens on the main menu: start a new game, play the tutorial, load a saved one, or quit.

### The goal

Every game is set a target for 1 January 2050, measured in what the company is worth
(`railroads.sim.company`): its cash, less any debt, plus the shares it owns at what they would
fetch today (`Owners.lot_price` for every 100), plus half of what its stations (with their levels,
storage upgrades and facilities), track and trains would cost today, as a train sells for half its
price. The new game page offers three difficulties, each with one target: Easy $50,000,000, Normal
$100,000,000 and Hard $150,000,000. Each also sets the starting cash and marks every good's price
up or down for the whole game (`START_CASHES` and `PRICE_FACTORS`): Normal starts with $100,000
and goods pay the boards' price, x1.00, Easy $150,000 and a quarter more, x1.25 (+0.25), and Hard
$80,000 and a quarter less, x0.75 (-0.25). The page lists the difficulties by name and shows the one
picked in three tiles: what goods pay against a normal game, the start cash and the goal for 2050. The board in the middle of the top bar shows the worth over the target, with what
it is made of on hover, and the Reports window charts it at the start of every month. The game
says when the company is first worth the target, and on 1 January 2050 whether it still is, the
clock waiting while the window is open; play goes on after that.

The cash can go below nothing, since upkeep is charged whatever it is. The moment it does, a
window warns the player and the cash on the board turns red over the months left: if six months in a row
begin with the cash below nothing, the company goes bankrupt and the game ends, leaving the main
menu or a save to load. A month begun above nothing starts the count again.

The targets are set by hand for now. A stand-in player (`railroads.sim.autoplay`) reaches $4 to
$6 billion by 2050 on six maps (`tools/goal_calibration.py`), but it lays no track, runs no
trains, gets its stations free and buys buildings on endless debt, so it is no measure of a real
game; bought only with the cash it has, it can afford nothing and goes bankrupt before 1870.

The tutorial (`railroads.tutorial`) is a premade game that is the same for every player: a small map
made for it, not grown from a seed (`railroads.tutorial.place`), the honeycomb of seven lots in the
middle of its place, in 1850 with the usual $100,000. Its hills, mountains, forests and lakes take
ragged shapes from smooth noise of fixed random numbers, and two rivers wind down to the south, none
across the line between the towns. Ashford is a farming village of a few houses, a bakery and a
church among some fifteen fields, four orchards, three chicken farms and a hop garden, with more
food than it eats, and a big furniture maker with no planks; Brookby a market town of houses and
tenements round a free cell, thinning out at its edge, with no field near and a brewery two cells
from its station. Four coal mines in the foothills of a few peaks and two logging camps with two
sawmills in the forest each have a hamlet, and the land around is for sale in lots like any game's.
Its months grow from a fixed seed, so they play out the same too. A window walks the player through
it a step at a time (`railroads.tutorial.steps`), in six chapters the menu offers: each step
explains something in a few lines, frames in brass the one thing to click next, on the map or in the
windows (`railroads.ui.spotlight`), and waits until it is done, however the player did it, or is
skipped. The cells to click carry their towns' names, and an arrow at the edge of the map points to
one out of sight. While a step wants a station in a cell, the station tool builds in no other.
Every button, key and click on the map that opens or builds something a step doesn't ask for is locked, and
greyed out, until the tutorial is over or at its last step; moving and zooming the map, the
speed, the menu and closing what is open always work. The view flies to the place of the next step, until the
player moves it. A
step standing on what earlier ones built, such as a train with a car for wheat, asks for that again
if it is gone, and is not done until it is back. One that waits for a train sends the
player to Done first while the train stands for its schedule to be set up. A step done goes on by itself after a second or two, longer if it tells what came of it or
was done before it was read, a bar on its Next button running out until then; the mouse on the
window holds it there. A step that had the player open something to look at goes on once that is
closed, and one that only explains and the end of a chapter wait for a click. An arrow goes back to
any step since the chapter the game began with, and a step gone back to stays until Next. The
basics: a station at Ashford and one at Brookby; track between them; speeding time up until the
month fills the station; a schedule, its stops, its cars out and back, and a train that can reach
Brookby; the first delivery, with what it brought and earned; a second and a third good dragged onto
one car, with an arrow from the good to the car, and which of them it takes. Goods: what buildings
hand out on their own before stations; the Satisfaction lens; the brewery out of the station's
reach, raising the station a level, for which the tutorial gives the money, a car of hops, the beer
brewed of them and the lines showing where it all went. Trains: a station among the mines joined to
the line, a coal train of its own, one train waiting for the other at a red signal, a second track,
what a ride costs with empty cars and waiting for full ones behind shut padlocks; the money for the
station, its track, the train and the second track is given. Works: what the furniture maker must
have and what is only a bonus; the sawmills whose planks no one near wants; a station in the woods
joined to the line, with the money given, and a train with a full car of planks; the furniture made
of them on the first train to Brookby, and what it earned against its planks and logs; how works
merge into big and mega ones. Supply and demand: the two boards; the cards of the new year, two of
supply and one of demand, the ones that suit the railway framed; and what the new levels did to
prices. In the other chapters the year turns without the cards, the lowest tiles going up by
themselves, until the tutorial is over. The company: the Towns lens; the reports, with what stations and track
cost a month; buying control of an orchard whose apples the train carries and a lot of land, for
both of which it gives the money; what the company is worth against
its target, and going bankrupt; and how to begin a game of one's own. Money given for a step skipped
is taken back. A chapter after the first starts with the railway the first builds three months old,
or ten for the cards of the next January, or goes on in the same game. As a step begins the tool in hand is put away, unless the step came by
itself and wants that tool, time slows to its usual speed, and the windows over the map close unless
the step goes on in them. The window (`railroads.ui.tutorial_panel`) stands clear of what its step
is about: on the right, on the left for the lenses, at the lower left over the trains and the
station window, and beside the boards, which leave it its column. It has no cross: it stays until the tutorial is
over. The progress is saved with the game.

A new game is set up first with:
- the map: one of the baked maps of real places, or a random place in the world (made from the
  world's map data in `world/`, see Map data). The baked maps are Poland, Germany, France (Paris and the Loire),
  Great Britain, Italy (Bologna and Florence), Moscow, Constantinople, the Alps, the Norwegian fjords,
  the US Northeast, California, the Colorado Rockies, Central Chile, Japan (Osaka to Nagoya),
  China's Yangtze delta and Southeast Australia, listed in `START_MAPS` in
  `src/railroads/maps/__init__.py`. Each is baked cut to its land, so some are long and thin or
  wide, and all are 2 km a hex; a game starts on a honeycomb of seven big hexagons, or lots, 8,200 hexes about
  200 km across on every map (`START_CELLS`), around the point each map sets (`StartMap.start`,
  `Lots.around`): one lot in the middle and six around it, each about 80 km across. Poland starts
  round Kraków, from the uplands to the Beskids and the Tatras. The new game page sorts the maps
  by how hard they are, Balanced, Hard and Extreme (`StartMap.level`), set by hand. A random place starts on a quarter of
  its land, in its middle (`Lots.around_middle`). The cut is for speed: every hex grows every
  month, before play and in it, so setting up a game and running a month both take about as
  long as the map is big. On an M3 Pro, seed 7, Poland's whole land (131,500 hexes) grows to
  1850 in 10.0 s and runs a month in 67 ms; half of it (65,700) in 5.6 s and 43 ms; a
  quarter of it (32,700) in 3.4 s and 24 ms; twice and four times the land take
  18 s and 118 ms, 34 s and 214 ms. About 1 s and 5 ms of that does not shrink with the map. On the code of 0.7.6 the
  start round Kraków sets up in about 3.4 s and runs a month in 27 ms, against 8 s and 63 ms for
  a quarter of Poland in its middle.
  The browser takes about twice as long. Drawing barely depends on the map's size, as only the
  chunks in view are drawn. The in-game help explains it under Map.

  The rest of the place can be bought in play, a lot at a time (`railroads.sim.lots`,
  `railroads.land`, `railroads.ui.land_offers`). Lots are big hexagons on a coarse hex lattice
  over the place's map, point up like its cells and numbered by axial coordinates, each a
  seventh of the starting land; a cell belongs to the lot its centre lies in. Any lot sharing a
  side with the player's land and holding some land is for sale, twelve at the start, the
  first for $377,000 and each after it for the next Fibonacci number of thousands ($610,000,
  $987,000, ...). Past the map's edge each lot shows the ground of the place's map there, its
  rivers, lakes, forests, hills and mountains without the buildings, laid out at every zoom as the
  board of hexagons the map is from afar and dimmed behind a chain and a padlock with its price, so
  what lies there is no surprise. A click asks to
  confirm; the lot is then cut from the place's map (`newgame.place_map`) and grown on its own
  from 850 to the year it is bought behind the waiting screen, with only a quarter of the
  buildings every map keeps at least one of, picked at random, and each novelty not built yet
  at a quarter of the chance it had over the years played. The game then moves onto the bigger
  map (`railroads.sim.regrid`): a lot bought above or to the left shifts every cell, and every
  station, train, stockpile and array moves with it. The map is the smallest rectangle of cells
  around the player's lots; its cells in lots not bought, a third of it at the start, are locked
  (`TileMap.locked`): nothing is built, grows or is routed there, and they cost a month about a
  fifth of what land in play does. A lot takes about 2 s to grow on the desktop and 3 s in the
  browser, and adds about 5 ms to a month. Lots go only as far as the place's own map;
- the seed, which picks the start location and grows the same towns again. The menu offers a
  new random one each time the game opens;
- the year play begins, so how long towns grow from 850 before it: 1850 is suggested, and play
  can't begin before 1804, the year of the first steam engine on rails (`EARLIEST_START_YEAR` in `src/railroads/newgame.py`);
- the starting money, the difficulty's ($100,000 on Normal) unless changed under "Cheats";
- under "For testing", how many years a stand-in player runs the railway first (`--simulate`).

Towns grow away from the window, which shows how far they have got: on a thread of its own on
the desktop, and in a web worker in the browser (`railroads.ui.web_setup`).

In play, Save and load in the Menu at the right end of the top bar (or F5) opens the saves window.
Save the game under a name of your own, or over an older save, and load any save. Main menu, in the
same Menu, goes back to the main menu, after asking. At the start of every year the game saves itself as "autosave 1", behind the
screen the year's supply and demand tiles are picked on, which a game loaded from it opens on. The
autosave before it moves to "autosave 2", keeping the last 2 (`AUTOSAVES` in
`src/railroads/saves.py`), so one bad save can't lose the game. Autosaves are written on a
background thread, so play doesn't stutter; in a browser, which has no threads, they are written a
little on each frame.

On the staging build only (the web build under `/staging/`, `src/railroads/channel.py`), on
1 January of every fifth year of play (1855, 1860, …) the autosave is also kept as a milestone,
named after the game and the year, such as "Poland, seed 7 – 1855". Milestones are never moved
down or written over: one played again from an older save gets a number, "– 1855 (2)". The dash
can't be typed in a save's name, so a milestone never clashes with the player's own saves. In the
Load tab, Export all hands over every milestone of the game being played in one zip file, a
download in the browser (`MILESTONE_YEARS` in `src/railroads/saves.py`).

A save holds the whole game: the towns and buildings, the track, the stations and their fixed
ends, the trains, the money, the history, the date (to the part of the month), the
random numbers to come, the month summaries and where the map was looked at. Loading it plays on
exactly as the game would have. Saves go in the player's data folder, not the repository:
`~/Library/Application Support/Railroads/saves` on macOS, `%APPDATA%\Railroads\saves` on Windows
and `~/.local/share/railroads/saves` on Linux. Each is a `.save` file: a header line in JSON
with the save format, the title and the date, then the game pickled and compressed. The format is
`SAVE_FORMAT` in `src/railroads/saves.py`. Bump it whenever a change to the simulation's classes
would make an older save load wrong; a save in another format is then refused with a message
saying so, not a crash. Saves are Python pickles, so only load saves you trust.

Any of the options below skips the menu and starts that game straight away. Without `--poland`
or `--map`, a game starts at a random, mostly-land spot in the world, on a 537 x 537 km map, played from the
honeycomb of seven lots in its middle. The limits for
that spot (longitude, latitude, how much land) are `START_REGION` in
`src/railroads/newgame.py`. Options:

```bash
uv run railroads --seed 42
```

replays the start location and buildings of seed 42, and

```bash
uv run railroads --poland
```

plays on the baked map of Poland, and `--map japan` (or any other key in `START_MAPS`) on that
baked map. Towns grow for 1,000 years before play starts, from the year 850,
so play begins in 1850;

```bash
uv run railroads --years 1100
```

grows them for 1,100 years instead, so play begins in 1950 with a century more growth behind it
and the clock showing 1950; play can begin no later than 2049 and runs on past 2050 for ever. A shorter history begins play earlier, but
not before 1804: `--years` below 954 is refused, and 1,000 years, beginning in 1850, is suggested.

```bash
uv run railroads --poland --seed 1 --simulate
```

lets a stand-in player play all 200 years first, printing the map every ten years, and then opens
the map in 2050 to look at the result (`--simulate 100` stops in 1950 instead, and the stand-in
goes on playing if the clock runs on). It builds 5 stations when play starts and 2 more each
decade, each on the free cell whose reach holds the most people no station serves yet. They stand
at the first level, reaching one hex out, every one raised to the second in 1900 and the third,
three hexes out, in 1950. It lays no track and runs no trains; every cell a station reaches is
served in full, and grows and glows as if trains brought it all it needs. Only the hexagon map is grown.

Drag the map or hold the arrow keys to move round it. Esc cancels track, a station move or a
facility being placed; with none half built it puts away the tool in hand, with no tool in hand it
closes every open window, and with none open it opens the Menu, which another Esc closes. The
tutorial stays, and an open question keeps Esc for itself.

In the corner of the view, a minimap (M to show or hide) printed on paper shows the whole map: its
land, with what you have not bought fainter, your track and stations, and the part on screen in a
frame with the rest lightly shaded. Click or drag on it to look there, and scroll over it to zoom it
in to x2, x4 or x8 around the view. Beside it, the world map (W) shows where the map lies in the
world.

Run the tests and linter:

```bash
uv run pytest
uv run ruff check
```

Tests build their maps with `tests/builders.py`: `flat_map(rows, cols)` is flat temperate grassland
unless a test passes its own layers, and `QUIET` is a growth rule that grows and trades nothing.

`src/railroads/sim` is the game logic and must never import the UI (ruff enforces this).
`src/railroads/mapgen` turns map data into a map. `src/railroads/ui` draws the game with
Dear ImGui (imgui-bundle).

`railroads.sim.railway` runs the trains. Its parts are:
- `trains`: engines, cars, stops and trains;
- `station_goods`: what stations hold;
- `track_network`: routes along the track and where trains are;
- `calls`: what a train does at a station.

`railroads.sim.game` holds one game: the buildings, the growing towns, the railway, the money and
the yearly history. It runs each month and every player action: building a station, laying
track, bulldozing and moving a station. Each action checks the price, pays it and returns what
to tell the player, so the map view only passes on clicks and shows the answer.

To check that a refactor changed nothing the game works out, run the fingerprint before and after
it; every line must match:

```bash
uv run python tools/fingerprint.py
```

It grows a seeded map of Poland and builds and plays on it through the map view's own clicks.
Then it hashes the buildings, money, trains, goods, history, messages, rendered chunks and
planned routes.

To check that a change to the drawing code left every pixel of the map as it was, save the
pixels of a fixed set of chunks before it and check them after it. The chunks cover flat land,
coast, towns, fields, woods, hills, mountains, track and stations, at both resolutions and every
way they are drawn; `--game` keeps the game it grows to start from next time:

```bash
uv run python tools/chunk_pixels.py save build/chunks.npz --game build/chunks-game.save
uv run python tools/chunk_pixels.py check build/chunks.npz --game build/chunks-game.save
```

## Maps

A map is a grid of hexagon cells (the grids can also be squares, which the game no longer uses),
where every cell has the same properties:
terrain (land, sea, lake, river), vegetation (barren, grass, forest), temperature (cold, normal,
hot), height in metres and whether a minor river flows through it. A minor river leaves the cell
land that anything can be built on and track crosses without a bridge for twice the price of
dry land, takes no room, and counts
as fresh water by a river for what grows in that cell, though not beside it. Each property is one numpy layer, saved together with the map's scale,
cell shape, bounds and data sources in one `.npz` file.

`railroads.mapgen` makes a map by laying a grid over a lon/lat box and filling in each property
with a strategy, in order, so a strategy can use the layers before it. Swap a strategy to change
where a property comes from.

The UI draws the map from those properties alone, always from the same direction, with north
up. The three furthest zoom levels show the map as a board of lit hexagons
(`railroads.ui.pixel.far_shader`) with the closer map's highest hills and mountains standing on it
(`far_relief`), small and faint on the two furthest, where buildings are to be found; the six
closest show it as pixel art, at 1, 2, 3, 4, 6 and 12 screen pixels per art pixel. The ground
under it is blended between its pixels and laid with a lit texture of grass and earth
(`railroads.ui.pixel.ground_texture`), fields and woods too, so it reads as one surface at every
zoom, while buildings stay pixel art. The closest is there for the trains: up close and in the
windows each engine and car is drawn from its 3D model once, large, and shrunk by averaging to as
fine as the screen (`railroads.ui.pixel.trains.FinePainter`).

- `railroads.ui.biomes`: every cell is a biome picked from terrain, relief, temperature and
  vegetation. Water is always water, mountains are grey rock or snow, hot and barren is desert,
  hot and forest is jungle.
- `railroads.ui.relief`: hills are drawn lighter, and wherever the land steps up a level the
  higher cell gets a bevel lit from the top-left of the screen.
- `railroads.ui.ground`: puts both together into the smooth ground picture.
- `railroads.ui.building_spots`: where each building stands in its share of the cell, drawn as a
  coloured dot when zoomed out (`railroads.ui.buildings`).
- `railroads.ui.pixel`: the pixel art.
  - **Ground shader** (`ground_shader`): the graphics card draws the ground under the chunks
    with a shader, each art pixel in its hex cell's colour with a grain of light and dark patches
    and light on the slopes, so the whole view shows crisp ground at once while chunks are still
    being drawn. On the desktop it runs through PyOpenGL; in the browser `webgl` makes the same
    calls on the WebGL 2 that imgui draws with. Where neither GL runs, the smooth ground picture
    shows under the chunks. The shader also blows the chunks' textures up to the zoom's scale,
    the same texels the CPU would make from an upload a fraction of the size.
  - **Ground** (`ground`): soft patches of a few shades per biome, with tufts of grass, sandy
    shores, rippled water and slopes lit from the top left by the land's real heights. Meadows
    (grassland, and the ground under mountains) are shaded smoothly instead: short pasture,
    darker rough grass with blades showing and dry yellowing patches blended into each other,
    with a fine grain, a few wild flowers and soft shade round each tree. Woods lie on a dark
    floor with a frayed edge that wanders off the sides of the forest cells in tongues and bays,
    round clearings where anything is built, and climb the mountains beside them to a ragged
    treeline, here right up to the rock and there far below it. Their trees (`woods`) are sprites
    like the buildings, broadleaved ones, spruces and palms in three sizes to the houses' scale,
    crown to crown but each on its own spot off the roads, worked out a chunk at a time as it is
    drawn; up the slopes they are spruces, thinner and smaller the higher they stand, and on hills
    the sunny sides are lighter and the far ones darker. So are the plants of
    orchards and plantations (`groves`), in even rows inside their fence, the crops of farms
    (`crops`), a sprite of a whole field, or of tufts along its rows where a minor river runs
    through it, the ground farm animals stand on (`farm_lands`), a sprite of all of it, or of
    clumps up to the banks of such a river, and the bushes, dry grass, boulders and, by the water,
    palms of the deserts (`drylands`). Single trees stand only out on open land.
    Savanna is drawn like meadow in its own grasses: golden grass, greener damp patches and
    bare red earth. The ground under groves is worked out at the zoom's full resolution, like the
    sprites, with strips of soil under rows of vines, hops, coffee and tea.
  - **Roads of villages and towns** (`town_roads`, `road_surfaces`): a dirt track where few people
    live round a road, setts where more do, and streets with pavements in the middles of towns,
    asphalt once homes want cars. What goes along them (`kerbside`) goes by the surface and by the
    age of the streets, which the world's supply brings on (`road_surfaces.Streets`): its tables
    say who walks, what drives and what waits at the kerbs of which roads in which ages and how
    often. All the roads are worked out at once, so that nothing comes twice along one and alike
    things lie far apart, and a road keeps what it has while the town round it changes.
  - **Level crossings** (`crossings`, `art.level_crossings`): where track crosses such a road on the
    level, but not on the way up to a bridge, at a buffer stop or before an engine shed, what closes
    the road goes by the age of the streets and by its surface. Each side of a crossing is a sprite
    turned along the six ways a road runs, and so is the hut of who minds it, left out where
    something stands already. What drives there queues before it (`kerbside`). The road rising to
    the rails and what lies between them are strips of the track's own (`track_ribbons.crossing`),
    drawn under its rails, so they fit however wide the track is and however it runs.
  - **Gardens, parks, squares and markets** (`town_fillers`, `plots`, `plot_layouts`): what
    fills the empty sixths of town cells, by the people round them. A layout says what stands
    where, in metres, on one sixth of a cell, on two side by side or in the middle of a cell with
    room for it, how often, and in which ages of the streets; what it leaves to chance, such as
    what grows in a bed, comes out different for every bed of a cell. Each cell takes its layouts
    in an order of its own, the commoner ones likeliest first, and fences run along the road and
    between some gardens. All the layouts are kept ready in one table for each age
    (`plots.PlotLooks.table`), from which the things of a chunk, every one a sprite, are set down
    at once as it is drawn, like the trees of the woods. To add a thing, build it in one of the
    modules `art.plot_things` names and list it there; to add a layout, write it into
    `plot_layouts`.
  - **Farmsteads** (`farmsteads`): each stands in the corner at the back of its field, or, where a
    minor river would run through it there, on the nearest dry ground, with nothing growing under
    it. Where it is not hot a sugar field grows beet rather than cane, before a farmstead of its
    own (`art.crops`).
  - **Hills and mountains** (`relief`): raised ground, not sprites. Every point gets a height from
    the map's own heights, with winding ridges and valleys carved into mountains. Hills stand one
    by one (`_downs`), each with a top, a shape and spurs of its own, over level valleys, and
    where they meet they run into each other. The ground lies level under everything built, track
    and rivers (`Elevation.settle`), so towns and lines lie in the valleys, and building among
    hills flattens the cell. A lone mountain cell still rises to a peak of its own. The picture
    lifts each point by its height (3.2 times as tall as true), so peaks and hills stand up and
    hide what lies behind them. Raised ground is lit from a low sun in the top left and coloured
    by its height above the valley and its steepness: green foothills, bare rock above the
    treeline, and snow above a wavy snowline with rock ribs on steep slopes. Hills catch the sun
    on one side and cast shade past the other; their tops are short pale turf, and the hollows
    between them lush, with bushes and small trees.
  - **Everything on the ground rises with it:** track, fields, trees, buildings, trains, the
    planned-track preview, cell outlines, station names and reach, and the cell the mouse picks.
  - **Track** (`track_art`, `track_ribbons`, `track_glsl`): a model at the scale of the houses, in
    metres, lit by the same sun as the buildings: dark timber sleepers, whole fours of them to a
    piece, on grey-brown ballast of small stones, on a low bank that runs out into the ground
    beside it, grass creeping over its foot where the ground is green, and thin rails with rusty
    feet and bright heads. Each track is laid out as a few long strips, and the graphics card
    works every sleeper, rail, shadow and stone out of how far along and across it each pixel
    lies, so it lies in the right perspective whichever way it runs and on bends. From afar it
    draws sleepers two or four as one and keeps each rail a whole bright line, so nothing
    shimmers as the map moves. Where tracks part, long timbers lie under both, and where track
    crosses other track its sleepers stop at the other's. Beside a bridge it climbs on a ramp on
    supports like the bridge's, and what stands on a bridge's near side, its railing, parapet or
    truss, comes as a picture of its own laid over the trains crossing it
    (`PixelLayer.draw_near_sides`). Over trains passing under a flyover what the map shows of it
    is drawn again, cut to its shape (`PixelLayer.draw_again`). Nothing grows where raised track
    would hide it. It is drawn finer than shown and averaged down, so its edges are smooth. It lies in the ground's picture, so trees and
    buildings stand over it. Buildings near it stand where
    they hide as little of it as they can without leaving their cell; one too tall for that, such
    as a skyscraper right before it, hides it and the trains behind (`before_trains`). The fences
    and gardens running out to it stop at its bank, and no lamp, cab, car or walker stands on it
    where it crosses a street or runs along one. On hills and mountains each point of it is
    lifted with the ground, so it climbs smoothly, and it is hidden wherever the raised ground
    shown in front of it lies further down the map. Through a station it runs straight, level
    even on hills, past the station's platform. Where nothing joins it, it ends short of its
    cell's edge at a buffer stop (`track_ends`): a small model of blocks in metres, drawn as flat
    shapes, with the bank rounded off past it and the ground strewn round it clear of the street.
  - **Models** (`models`): trains are small models of boxes, cylinders and roofs, drawn with the
    map's own projection, shaded by the light and outlined.
  - **Lit scenes** (`art.lit_scene`): ports, fisheries, stations, the mirror works, the oil well
    (`art.oil_field`), the oil refineries (`art.oil_refinery`), the coal mines (`art.coal_mines`),
    the breweries (`art.breweries`) and the farmsteads of wheat, sugar and hops
    (`art.lit_farmsteads`) are whole scenes of models in metres under one sun with its shadows, the
    ports, stations, mirror works, oil well, refineries, coal mines and breweries after real ones.
    Mirrors give back the sky, and still water and oil what stands round them. Through clear glass
    (`Scene.clear`) shows what stands behind it, such as the kettles of a brewery in the lamplight
    of their hall (`Scene.lamplit`). Smoke, steam and flames are drawn apart and laid over the model
    (`art.oil_parts`), and name boards spell real words. What goes along the roads
    (`art.street_life`) is drawn the same way, each thing turned along the six ways a road runs:
    people put together from a list of what they wear (`art.figures`, `art.street_folk`),
    carriages and carts, bicycles, and cars, lorries and buses whose bodies are a few lines along
    them (`art.motor_parts`).
    So is what stands in gardens, parks and squares (`art.plot_things`), but for its trees
    (`art.plot_trees`), made like those of the woods, and its lawns and paving
    (`art.plot_grounds`).
    A station (`art.stations`) is drawn turned along each of the four ways track runs, its
    platform apart from what stands on it and from what reaches over the track, such as a
    footbridge, which trains pass under (`before_trains`). Each level has two or three looks, and
    the cell a station stands in picks one of them.
  - **Chunks:** the map is drawn in 256-pixel chunks as the view reaches them and kept as textures
    (`world`). Each chunk is put together from the ground, the track (`track_art`) and what stands
    on it (`scenery`); `projection` says where map points land in the picture, and `noise` gives
    the smooth randomness everything is textured with.
  - **Fine drawing:** wherever an art pixel covers an even number of screen pixels (2 and 4 times,
    and every zoom on a Retina screen), track, trees and buildings are drawn at 2× from the finer
    sprite sheet, so their outlines and windows stay thin. Ground, hills and mountains are worked
    out at 1× and blown up.
  - **Cost:** at 2×, a chunk takes about 30 ms to draw on the desktop, or about 65 ms over
    mountains. The heights are worked out once, about 0.3 s when the pixel map is first shown.
  - **Drawn in the background** (`layer`, `painter`): chunks are drawn on a thread of their own,
    never inside a frame, so panning and month turns don't stall on them. Until a chunk is ready
    the ground beneath shows, and a chunk that changed keeps its old texture. The painter draws
    the chunks in view first, newest first, and forgets ones nobody asked for in the last second;
    the view fills in from its middle out. A game being loaded draws its first view's chunks
    during loading.
    What stands in a chunk, some 16,000 trees in deep woods, is worked out in short steps, a few
    milliseconds of each frame, and while the map moves ahead of the view
    (`PixelWorld.scenery_ready`).
  - **Web workers** (`web_painter`, `copies`, `web/painter.js`): in the browser, where Python
    can't start threads, the page starts up to four web workers, each a Python of its own with a
    copy of the pixel world, pickled whole while a game loads and kept up with the buildings,
    track, forests and satisfaction it changes with. Several chunks are drawn at once while the
    frames carry on. Until a worker is ready, or if all of them fail, chunks are drawn on the
    frames, one a frame, once the map and the mouse stand still. `?painters=N` on the page sets
    how many start. The page copies the bytes the workers are sent and send back straight from
    and into Python's memory by their address there, as Pyodide's own conversions go wrong once
    that memory passes 2 GiB.
  - **Sharper mountains** (`layer`): on the desktop, a chunk where hills or mountains rise shows
    first as it is quickly drawn, then is drawn again with the heights, lift and colours of its
    raised ground at 2× (about 0.15 s), which takes its place once ready. A chunk drawn again
    because something in it changed, or let go to save memory, is refined again the same way. The
    browser shows raised chunks as quickly drawn, whether the frames or the workers draw them.
  - **Month turns** touch only what changed: building spots and field plots are kept per cell
    (`ui.building_spots`), the smooth ground picture is touched up only in cells whose colour
    changed (`ui.ground`) and painted again during the turn only if the last frame showed it, and
    the year's autosave is taken over the frames after the tiles' screen opens.
- `railroads.ui.map_view`: the map view, which owns the layers and the order they draw in. Beside it:
  `map_input` (mouse and keys), `map_tools` (what clicks do with each build tool), `map_overlays`
  (outlines, grid lines, station names, compass, search marks, the status strip, hover card and
  the Shift satisfaction tint), `supply_lines` (what the building looked at traded with whom last
  month) and `map_corner` (the buttons above the minimap).
- `railroads.ui.top_bar`: the bar along the top, with the board of the company's money
  (`money_board`) and the Menu (`game_menu`).
- `railroads.ui.minimap`: the world with the map marked on it, from a quarter-degree picture of
  the world's land baked into `src/railroads/maps/world-land.npz`, next to the whole map with the
  railway, on the same paper as the map beside a schedule.
- `railroads.ui.route_map`: the map beside a schedule or a train, like a railway map printed on
  paper. The graphics card draws the land and the railway on it (`pixel.paper_shader`, fed by
  `paper_land`) from a few bytes for every cell, working every pixel out from the cells round it, so
  it is as sharp at every zoom, or with no OpenGL the railway alone on plain paper. The minimap has
  a shader of its own by the same programs (`PaperLand.another`). `name_spots`
  finds each station's name a place clear of the other names, the stations and the track, with room
  by it for a hovered good's amounts; one with no room by its station stands further off, tied to it
  by a thin line, or is left out unless the schedule stops there.

The sprites are drawn in code by `railroads.ui.pixel.art`, one module per family (nature, homes,
farms, mines, industry, commerce, military, churches, stations, landmarks), with the Painter in
`painter` and shared pieces in `parts`. They are saved to
`src/railroads/ui/pixel/sprites.png`, with `sprites.json` saying where each one sits and which pixel
stands on the ground. `sprites@2x.png` and `sprites@4x.png`, with their `.json`, hold the same
sprites drawn two and four times as finely, in the same order, and the finer `.json` files say where
each sits at the closer zooms. The same drawing code makes them with every coordinate doubled and lines
kept one pixel wide, and hills and mountains are blown up. Repaint a PNG by hand to change a sprite;
to start over from the code, run:

```bash
uv run python tools/build_sprites.py
```

The signals beside the track have a small sheet of their own, `signals.png` with `signals.json`,
drawn once as finely as the map is seen by `railroads.ui.pixel.art.signals` and shrunk to every
other zoom. After a change to them run:

```bash
uv run python tools/build_signals.py
```

Relief (flat, hills, mountains) comes from how steeply each cell climbs to its neighbours:
hills from a 3% grade, mountains from 8%. `railroads.sim.track_rules` says what that means for
play: no track on mountains except in a tunnel, and on hills track costs half as much again,
trains run at 70% speed and burn half as much again.

## Building

`railroads.sim.constructions` holds what the player can build and the rules for where it fits.
Every cell has room for 6 units:

- Track is laid one piece per cell, from one of the cell's track points to another. Through the
  middle of an edge, track runs into the neighbour; through a corner, it runs along the edge
  between the two cells beside it and into the cell beyond. On a hexagon track uses the six
  edges and only the top and bottom corners, so it runs across, along both diagonals and
  straight up and down: eight directions. On a square it uses all eight points. A piece turns
  at most 60°.
- Single track takes 1 unit, double track 2 and quadruple track 4, so a cell with a double track still fits four
  houses. Either can be electric, with wires overhead that electric engines need: `Track.electric`
  says so for a piece, and `Constructions.electrified(cell)` for a cell (every piece in it, or
  the piece between two given track points). It can also carry a maglev guideway (`Track.maglev`):
  a concrete beam on pillars above its rails, one over single track and two over wider track,
  which only maglev engines run on, and they on nothing else. Laid over rails it leaves them
  (`Track.rails`), so other trains run on under it; laid on its own it has none. Maglevs and the
  trains under them are signalled apart and never wait for each other.
- Track lies on the ground (x2 cost across a minor river), on a bridge over a river or lake (x25
  wooden, x50 stone, x75 steel, x125 concrete), or in a tunnel through mountains (about x67).
- A station fills its whole cell. Its own track runs straight through it one way (across,
  along either diagonal, or up and down), set when it is built and kept after, whatever track
  is laid round it. Track joins it only at its two ends, its way in and its way out; a line
  coming from the side has to come round to an end, on track paid for like any other.
- A building takes one, two, three or all six units. Mines, salt works, limestone quarries, homes,
  bakeries, taverns, clubs, sushi huts and hotels can be built in mountains, and ports need water
  next to them.

## Growth

`railroads.sim.growth` grows the whole map by itself, by the ladders of `railroads.sim.ladders`,
like a cellular automaton, one month at a time: towns, farms, orchards, mines, logging camps, sawmills, ports and several kinds of factory. Its
other jobs live beside it:
- `railroads.sim.room`: making room for track and stations, buildings spilling into nearby cells,
  rehousing people and putting the player's buildings up again.
- `railroads.sim.ownership`: what the player owns and is paid.
- `railroads.sim.station_trade`: settling goods with the stations and rewarding growth near them.
- `railroads.sim.forests`: the forest changes.

Every building gives points of one kind (`railroads.sim.points`), a few some of other kinds as well
(`railroads.sim.ladders.ALSO_GIVES`), and each cell adds up the points of every kind in its
neighbourhood: the cell, the six around it and the twelve past them, 19 cells
(`railroads.sim.growth.NEIGHBOURHOOD_STEPS`):

| Points | Buildings |
|---|---|
| Population | house 1, tenement (kamienica) 6, block of flats 16, skyscraper 48 |
| Food | farm, orchard, date palms, banana plantation, orange farm, sugar field, potato farm, rice paddy, soy field, tea plantation, cattle ranch, flax field, hop garden, beekeeper, incense grove 1 |
| Ore | mine, clay pit, limestone quarry, sand pit 1 |
| Timber | logging camp 1 |
| Trade | port 1, big port 2, mega port 4 |
| Industry | skyscraper 3, factory 1, big factory 3, mega factory 6, cannery 2, steel mill 3, shipyard 3, machine works, plastics works, appliance factory 3, coal power plant 5, diesel and gas power plants 4, other works 2 |
| Heavy industry | steel mills, chemical, nitrogen and cement works, gasworks, refineries, foundries, brickworks, glassworks and aircraft factories, as many as their industry points |
| Corporate | jeweller, mint, sculptor, perfumery, car dealer 1, fashion house, carpet weaver, clock maker, mirror maker, saddler, block of flats 2, hospital 5, manor 8, skyscraper 10, royal palace 15, space center 25, World's Fair hall, Pear Company headquarters 50 |
| Entertainment | tavern, sushi hut 1, club 3, hotel, theatre 5, film studio 10, spa resort 15, amusement park 40, Olympic stadium 100 |
| Worship | church 5, basilica 20, cathedral 50, St. Peter's Basilica 2137 |

Each kind of building grows on its own ladder. Every month each cell may take a turn on each
ladder, with the ladder's base chance, plus its chance for every doubling of each kind of points
nearby (log2 of one more than the points), plus the worth of the served buildings in the cell
itself, but none until the neighbourhood holds the points the ladder needs. Because points nearby
count by their doublings, growth from neighbours alone stays steady instead of compounding. Every
house draws more houses, from the first one on, so that they gather into towns.
Buildings breed by the square of how satisfied they are (`railroads.sim.growth`): a cell's
chance of another of a ladder's kinds is its base chance plus, for every doubling of the points
around that draw it, the base chance again and, for every building of its kind in the cell times
the square of its satisfaction, the ladder's own breeding number (`own_pull`, the Chance column
below; for homes every point of population per doubling). Half satisfied, a building breeds a quarter as fast as fully satisfied, and at 150% more
than twice as fast, so the base chance holds anywhere the land allows, good surroundings raise it,
and what the player keeps well supplied breeds far faster than what makes do on its own.
What draws and what keeps away each kind of points is one table, by kinds of points only, never
by single kinds of building (`railroads.sim.breeding.DRAWN_BY`, the Drawn by column below): a
weight above nothing draws, and points that keep a ladder away divide its whole chance by one
plus them, each times its weight. The ring two cells away counts half as much
(`railroads.sim.breeding.FAR_SHARE`), except where it turns round (`FAR`): mines, heavy
industry and soldiers keep homes away from right beside them but draw them from two cells away,
where those who work there live. Only a building's own kind breeds it, so a served sawmill
breeds sawmills and no other works.
The land weighs a kind's coming up, its base chance and what the points around add to it, by its
vegetation, relief, temperature and the best water next to the cell; what its satisfied buildings
breed it only allows or not, so a kind comes up likelier where the land suits it and then breeds
alike wherever it may stand, and land that rules it out (mountains for most) rules out breeding
too. Rivers, lakes and minor rivers (in their own cell only) are fresh water; the sea is salty, so it helps no more
than dry land unless a row names it:

<!-- table: growth -->
| Ladder | Chance per month: base + base per doubling of what draws it + per satisfied building, by the square of its satisfaction (for homes each point, per doubling) | Drawn by (half as much two cells away) | Needs nearby | Limits | Land |
|---|---|---|---|---|---|
| House, tenement, block of flats | 0.0000015 + (0.0000015 + 0.0003 per satisfied point) per doubling | population x3, trade, industry, entertainment x2, corporate x2, worship; kept off by ore, heavy industry x8, military; two cells away drawn by ore, heavy industry, military |  |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Farm | 0.00000024 + 0.00000024 per doubling + 0.00000094 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x0.1, forest x0.02, grass x10, hills x0.1, none in mountains, cold x0.2, hot x0.6, by river x4, by lake x4 |
| Orchard | 0.00000011 + 0.00000011 per doubling + 0.00000045 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x0.2, forest x0.1, grass x10, hills x0.3, none in mountains, cold x0.05, hot x0.01, by river x3, by lake x3 |
| Date palms | 0.00000017 + 0.00000017 per doubling + 0.00000068 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | grass x0.2, none on forest, hills x0.7, none in mountains, none in the cold, none in the mild, by river x20, by lake x20 |
| Banana plantation | 0.00000085 + 0.00000085 per doubling + 0.0000034 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | none on barren, none on grass, none in mountains, none in the cold, none in the mild, by river x2, by lake x2 |
| Orange farm | 0.00000011 + 0.00000011 per doubling + 0.00000045 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | none on barren, none on forest, grass x10, hills x0.3, none in mountains, none in the cold, none in the mild, by river x2, by lake x2 |
| Cocoa plantation | 0.00000045 + 0.00000045 per doubling + 0.0000018 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | none on barren, none on grass, none in mountains, none in the cold, none in the mild, by river x2, by lake x2 |
| Trapper | 0.00000015 + 0.00000015 per doubling + 0.0000006 per satisfied building | population, food x2; kept off by ore, heavy industry x2 |  | 1 a cell, 2 a neighbourhood | none on barren, none on grass, none in mountains, mild x0.3, none in the hot |
| Mink farm | 0.000000075 + 0.000000075 per doubling + 0.0000003 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population | from 1900 | none on barren, forest x0.2, grass x10, none in mountains, none in the hot |
| Silk farm | 0.0000000022 + 0.0000000022 per doubling + 0.000000009 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | none on barren, none on forest, grass x10, none in mountains, none in the cold, mild x0.6, hot x1 |
| Vineyard | 0.0000000075 + 0.0000000075 per doubling + 0.00000003 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | none on barren, none on forest, grass x10, flat x0.5, hills x0.5, none in mountains, none in the cold, mild x0.8, hot x1, by river x1.5, by lake x1.5 |
| Sugar field | 0.000000066 + 0.000000066 per doubling + 0.00000026 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x0.05, forest x0.02, grass x10, hills x0.1, none in mountains, none in the cold, mild x0.6, hot x1, by river x3, by lake x2 |
| Mine | 0.0000015 + 0.0000015 per doubling + 0.000006 per satisfied building | ore, industry |  | from 1700, 2 a cell, 8 a neighbourhood | forest x0.6, grass x0.8, flat x0.01, hills x0.4, mountains x1, cold x0.8, beside mountains x3 |
| Iron mine | 0.000000032 + 0.000000032 per doubling + 0.00000013 per satisfied building | ore, industry |  | 1 a cell, 2 a neighbourhood | forest x0.6, grass x0.8, flat x0.01, hills x0.4, mountains x1, cold x0.8, beside mountains x3 |
| Silver mine | 0.000000015 + 0.000000015 per doubling + 0.00000006 per satisfied building | ore, industry |  | 1 a cell, 1 a neighbourhood | forest x0.6, grass x0.8, flat x0.01, hills x0.4, mountains x1, cold x0.8, beside mountains x3 |
| Copper mine | 0.00000019 + 0.00000019 per doubling + 0.00000076 per satisfied building | ore, industry |  | 1 a cell, 2 a neighbourhood | forest x0.6, grass x0.8, flat x0.01, hills x0.4, mountains x1, cold x0.8, beside mountains x3 |
| Logging camp | 0.0000058 + 0.0000058 per doubling + 0.00015 per satisfied building | ore x2, timber, industry |  | 1 a cell, 3 a neighbourhood | none on barren, none on grass, hills x0.8, none in mountains, hot x0.6, by river x1.5, by lake x1.2, by sea x1, only where forest meets open flat land, at least 4 forest cells around, by the share of forest around |
| Port, big port, mega port | 0.00000022 + 0.00000022 per doubling + 0.0000009 per satisfied building | population, trade, industry, corporate |  | 1 a cell | hills x0.5, none in mountains, never away from water, by river x0.3, by sea x1, by lake x0.3 |
| Fishery | 0.0000067 + 0.0000067 per doubling + 0.000082 per satisfied building | population, food x2; kept off by ore, heavy industry x2 |  |  | none in mountains, never away from water, by sea x2, by lake x0.15, by river x0.07, minor rivers count for nothing |
| Factory, big factory, mega factory | 0.0000003 + 0.0000003 per doubling + 0.000012 per satisfied building | population, ore x2, industry, trade x4, military |  | from 1780 | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Cannery, big cannery, mega cannery | 0.00000011 + 0.00000011 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 1 food | from 1810 | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Steel mill, big steel mill, mega steel mill | 0.00000042 + 0.00000042 per doubling + 0.004 per satisfied building | heavy industry x2, ore x2, oil x2, industry, trade x4; kept off by population; two cells away drawn by population x2 |  |  | forest x0.2, hills x0.8, none in mountains, by river x1.5, by lake x1.2, by sea x1.2 |
| Shipyard | 0.000003 + 0.000003 per doubling + 0.00036 per satisfied building | population, ore x2, industry, trade x4, military | 1 trade |  | hills x0.3, none in mountains, never away from water, by sea x1, by lake x0.4, by river x0.3 |
| Gold mine | 0.000000006 + 0.000000006 per doubling + 0.000000024 per satisfied building | ore, industry |  | 1 a cell, 1 a neighbourhood | forest x0.6, grass x0.8, flat x0.01, hills x0.4, mountains x1, cold x0.8, beside mountains x3 |
| Diamond mine | 0.0000000018 + 0.0000000018 per doubling + 0.0000000072 per satisfied building | ore, industry |  | 1 a cell, 1 a neighbourhood | forest x0.6, grass x0.8, flat x0.01, hills x0.4, mountains x1, cold x0.8, beside mountains x3 |
| Oil well | 0.000000015 + 0.000000015 per doubling + 0.00000006 per satisfied building | oil, industry |  | 1 a cell, 2 a neighbourhood | barren x5, forest x0.3, hills x0.5, none in mountains, never by river, never by lake, never by sea |
| Salt works | 0.000000015 + 0.000000015 per doubling + 0.00000006 per satisfied building | ore, industry |  | 1 a cell, 1 a neighbourhood | hot x1.5, by sea x3, by lake x1.5, none on flat land away from the sea and lakes |
| Cotton field | 0.00000015 + 0.00000015 per doubling + 0.0000006 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x0.1, none on forest, hills x0.1, none in mountains, none in the cold, none in the mild, by river x2, by lake x1.5 |
| Coffee plantation | 0.000000075 + 0.000000075 per doubling + 0.0000003 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population | from 1700 | none on barren, none in flat, none in mountains, none in the cold, none in the mild |
| Rubber plantation | 0.000000037 + 0.000000037 per doubling + 0.00000015 per satisfied building | population, food x2; kept off by ore, heavy industry x2 |  | 1 a cell, 2 a neighbourhood | none on barren, none on grass, none in mountains, none in the cold, none in the mild |
| Incense grove | 0.000000015 + 0.000000015 per doubling + 0.00000006 per satisfied building | population, food x2; kept off by ore, heavy industry x2 |  | 1 a cell, 1 a neighbourhood | none on grass, none on forest, hills x3, none in mountains, none in the cold, none in the mild |
| Sawmill | 0.00000018 + 0.00000018 per doubling + 0.001 per satisfied building | population, ore x2, industry, trade x4, military |  |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Textile mill, big textile mill, mega textile mill | 0.000000097 + 0.000000097 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  | from 1780 | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Furniture maker, big furniture maker, mega furniture maker | 0.000000059 + 0.000000059 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Winery, big winery, mega winery | 0.000000024 + 0.000000024 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Barrel maker, big barrel maker, mega barrel maker | 0.000000015 + 0.000000015 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Tool works, big tool works, mega tool works | 0.000000097 + 0.000000097 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 3 industry |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Chemical works, big chemical works, mega chemical works | 0.00000022 + 0.00000022 per doubling + 0.004 per satisfied building | heavy industry x2, ore x2, oil x2, industry, trade x4; kept off by population; two cells away drawn by population x2 | 4 industry | one per 20,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Nitrogen works | 0.00000072 + 0.00000072 per doubling + 0.000087 per satisfied building | heavy industry x2, ore x2, oil x2, industry, trade x4; kept off by population; two cells away drawn by population x2 | 4 industry | one per 8,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Refinery, big refinery, mega refinery | 0.00000019 + 0.00000019 per doubling + 0.004 per satisfied building | heavy industry x2, ore x2, oil, industry, trade x4; kept off by population; two cells away drawn by population x2 |  | one per 10,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Car factory, big car factory, mega car factory | 0.0000022 + 0.0000022 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 9 industry | one per 40,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Electronics plant, big electronics plant, mega electronics plant | 0.00000022 + 0.00000022 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 4 industry | one per 30,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Aircraft factory, big aircraft factory, mega aircraft factory | 0.0000054 + 0.0000054 per doubling + 0.004 per satisfied building | heavy industry x2, ore x2, oil x2, industry, trade x4, air travel x20; kept off by population; two cells away drawn by population x2 | 9 industry | one per 40,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Tank factory, big tank factory, mega tank factory | 0.0000024 + 0.0000024 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 9 industry | one per 40,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Brickworks, big brickworks, mega brickworks | 0.000000043 + 0.000000043 per doubling + 0.004 per satisfied building | heavy industry x2, ore x2, oil x2, industry, trade x4; kept off by population; two cells away drawn by population x2 |  |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Glassworks, big glassworks, mega glassworks | 0.000000019 + 0.000000019 per doubling + 0.004 per satisfied building | heavy industry x2, ore x2, oil x2, industry, trade x4; kept off by population; two cells away drawn by population x2 |  |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Brewery, big brewery, mega brewery | 0.00000028 + 0.00000028 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 2 population |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Distillery, big distillery, mega distillery | 0.00000034 + 0.00000034 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 2 population | from 1600 | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Sake brewery, big sake brewery, mega sake brewery | 0.0000016 + 0.0000016 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 2 population |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Soy sauce brewery, big soy sauce brewery, mega soy sauce brewery | 0.0000016 + 0.0000016 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 2 population |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Tannery, big tannery, mega tannery | 0.000000027 + 0.000000027 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Shoe factory, big shoe factory, mega shoe factory | 0.000000048 + 0.000000048 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 2 population | from 1850 | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Paper mill, big paper mill, mega paper mill | 0.000000081 + 0.000000081 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  | from 1150 | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Printing works, big printing works, mega printing works | 0.00000022 + 0.00000022 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  | from 1600, one per 20,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Sugar refinery, big sugar refinery, mega sugar refinery | 0.000000049 + 0.000000049 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  | from 1800 | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Porcelain works, big porcelain works, mega porcelain works | 0.00000006 + 0.00000006 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  | from 1710 | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Machine works, big machine works, mega machine works | 0.0000011 + 0.0000011 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 3 industry |  | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Cement works, big cement works, mega cement works | 0.00000011 + 0.00000011 per doubling + 0.004 per satisfied building | heavy industry x2, ore x2, oil x2, industry, trade x4; kept off by population; two cells away drawn by population x2 |  | from 1840 | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Plastics works, big plastics works, mega plastics works | 0.00000022 + 0.00000022 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 4 industry | one per 30,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Appliance factory, big appliance factory, mega appliance factory | 0.00000022 + 0.00000022 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 4 industry | one per 30,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Jeweller | 0.00003 + 0.00003 per doubling + 0.00012 per satisfied building | population x2, corporate; kept off by heavy industry | 65 population | 10 cells apart, one per 26,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Mint | 0.000037 + 0.000037 per doubling + 0.00015 per satisfied building | population x2, corporate; kept off by heavy industry | 65 population | 10 cells apart, one per 40,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Piano factory | 0.0000024 + 0.0000024 per doubling + 0.00019 per satisfied building | population, ore x2, industry, trade x4, military | 65 population | from 1820, 10 cells apart, one per 40,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Fashion house | 0.0000024 + 0.0000024 per doubling + 0.000019 per satisfied building | population x2, corporate; kept off by heavy industry | 65 population | from 1858, 10 cells apart, one per 40,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Car dealer | 0.00000075 + 0.00000075 per doubling + 0.000003 per satisfied building | population x2, corporate; kept off by heavy industry | 65 population | one per 16,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Military outpost, military base, headquarters | 0.00000015 + 0.00000015 per doubling + 0.0000018 per satisfied building | military; kept off by population |  | from 1800 | forest x6, none in mountains |
| Gun factory, big gun factory, mega gun factory | 0.00000016 + 0.00000016 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  | from 1800, one per 26,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Airport | 0.00000075 + 0.00000075 per doubling + 0.000003 per satisfied building | population x2, aircraft factory x20 | 65 population | from 1920, one per 20,000 land cells | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Church, basilica, cathedral, St. Peter's Basilica | 0.0000037 + 0.0000037 per doubling + 0.000075 per satisfied building | population x2; kept off by heavy industry | 15 population | 1 a cell, 4 cells apart | none in mountains |
| Beekeeper | 0.000000026 + 0.000000026 per doubling + 0.00000011 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population | 1 a cell, 1 a neighbourhood | none on barren, forest x0.4, none in mountains, cold x0.1 |
| Bakery, big bakery, mega bakery | 0.00000096 + 0.00000096 per doubling + 0.00078 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | 2 population |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Butcher, big butcher, mega butcher | 0.0000006 + 0.0000006 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military, cattle ranch x2, pig farm x2, chicken farm x2, sheep farm x2 | 2 population | from 1600 | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Gasworks, big gasworks, mega gasworks | 0.000000081 + 0.000000081 per doubling + 0.004 per satisfied building | heavy industry x2, ore x2, oil x2, industry, trade x4; kept off by population; two cells away drawn by population x2 |  | from 1820 | forest x0.2, hills x0.8, none in mountains, cold x0.7, by river x1.5, by sea x1.3, by lake x1.2 |
| Potter, big potter, mega potter | 0.00000048 + 0.00000048 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 2 population |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Dairy, big dairy, mega dairy | 0.00000045 + 0.00000045 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 2 population |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Tile works, big tile works, mega tile works | 0.000000019 + 0.000000019 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military | 15 population |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Foundry, big foundry, mega foundry | 0.00000011 + 0.00000011 per doubling + 0.004 per satisfied building | heavy industry x2, ore x2, oil x2, industry, trade x4; kept off by population; two cells away drawn by population x2 |  | from 1800 | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Sausage maker, big sausage maker, mega sausage maker | 0.00000036 + 0.00000036 per doubling + 0.0016 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | 15 population | from 1850 | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Tofu maker, big tofu maker, mega tofu maker | 0.00000027 + 0.00000027 per doubling + 0.0016 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | 2 population |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Miso maker, big miso maker, mega miso maker | 0.00000027 + 0.00000027 per doubling + 0.0016 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | 2 population |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Fish drying shed, big fish drying shed, mega fish drying shed | 0.00000054 + 0.00000054 per doubling + 0.0016 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | 2 population |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Juice works, big juice works, mega juice works | 0.00000018 + 0.00000018 per doubling + 0.0016 per satisfied building | population, ore x2, industry, trade x4, military |  | from 1870 | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Cola bottling plant | 0.000000054 + 0.000000054 per doubling + 0.0000044 per satisfied building | population, ore x2, industry, trade x4, military |  |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Carpet weaver, big carpet weaver, mega carpet weaver | 0.00000011 + 0.00000011 per doubling + 0.0016 per satisfied building | population x2, corporate; kept off by heavy industry | 15 population | from 1700 | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Sculptor | 0.00000036 + 0.00000036 per doubling + 0.0000014 per satisfied building | population x2, corporate; kept off by heavy industry | 15 population |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Perfumery | 0.00000011 + 0.00000011 per doubling + 0.00000043 per satisfied building | population x2, corporate; kept off by heavy industry | 35 population | from 1700 | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Chocolate factory | 0.00000024 + 0.00000024 per doubling + 0.0000097 per satisfied building | population, ore x2, industry, trade x4, military | 15 population | from 1830 | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Crystal glassworks | 0.00000011 + 0.00000011 per doubling + 0.0000044 per satisfied building | population, ore x2, industry, trade x4, military | 35 population | from 1700 | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Clock maker, big clock maker, mega clock maker | 0.00000054 + 0.00000054 per doubling + 0.0016 per satisfied building | population x2, corporate; kept off by heavy industry | 35 population | from 1880 | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Mirror maker, big mirror maker, mega mirror maker | 0.00000054 + 0.00000054 per doubling + 0.0016 per satisfied building | population x2, corporate; kept off by heavy industry | 35 population | from 1700 | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Saddler, big saddler, mega saddler | 0.00000011 + 0.00000011 per doubling + 0.0016 per satisfied building | population x2, corporate; kept off by heavy industry | 15 population |  | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Manor | 0.0000003 + 0.0000003 per doubling + 0.0000096 per satisfied building | population x2, corporate; kept off by heavy industry | 35 population | 1 a cell, 1 a neighbourhood | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Theatre | 0.0000003 + 0.0000003 per doubling + 0.000006 per satisfied building | population x2; kept off by heavy industry | 65 population | 1 a cell, 1 a neighbourhood | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Hospital | 0.0000003 + 0.0000003 per doubling + 0.000006 per satisfied building | population x2, corporate; kept off by heavy industry | 65 population | from 1850, 1 a cell, 1 a neighbourhood | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Potato farm | 0.00000045 + 0.00000045 per doubling + 0.0000018 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population | from 1600 | barren x0.05, forest x0.02, grass x10, hills x0.2, none in mountains, mild x0.8, hot x0.05, by river x2, by lake x2 |
| Rice paddy | 0.00000024 + 0.00000024 per doubling + 0.00000094 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x0.05, none on forest, grass x10, hills x0.3, none in mountains, none in the cold, hot x1.2, away from water x1, by sea x1, by river x4, by lake x4, only within 41° of the equator |
| Soy field | 0.000000079 + 0.000000079 per doubling + 0.00000032 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x0.05, forest x0.02, grass x10, hills x0.1, none in mountains, none in the cold, by river x2, by lake x2, only between 95°E to 150°E and 18°N to 50°N |
| Maize field | 0.0000001 + 0.0000001 per doubling + 0.00000042 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x0.05, forest x0.05, grass x10, hills x0.1, none in mountains, none in the cold, hot x1.2, by river x2, by lake x2 |
| Tea plantation | 0.000000047 + 0.000000047 per doubling + 0.00000019 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | none on barren, forest x0.2, flat x0.3, hills x0.3, none in mountains, none in the cold, by river x1.5, by lake x1.5, only between 65°E to 150°E and 10°S to 36°N |
| Cattle ranch | 0.00000002 + 0.00000002 per doubling + 0.000000078 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x0.1, forest x0.05, grass x10, hills x0.1, none in mountains |
| Pig farm | 0.00000001 + 0.00000001 per doubling + 0.00000004 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x0.1, forest x0.05, grass x10, hills x0.1, none in mountains, hot x0.3 |
| Chicken farm | 0.000000019 + 0.000000019 per doubling + 0.000000077 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x0.1, forest x0.05, grass x10, hills x0.2, none in mountains, hot x0.3 |
| Sheep farm | 0.000000075 + 0.000000075 per doubling + 0.0000003 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | barren x1.5, forest x0.05, hills x1, none in mountains, cold x0.1, hot x0.1 |
| Flax field | 0.0000000076 + 0.0000000076 per doubling + 0.00000003 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | none on barren, forest x0.02, grass x10, hills x0.1, none in mountains, mild x0.6, none in the hot, away from water x0.3, by river x3, by lake x2 |
| Hop garden | 0.000000014 + 0.000000014 per doubling + 0.000000057 per satisfied building | population, food x2; kept off by ore, heavy industry x2 | fewer than 7 population |  | none on barren, forest x0.05, grass x10, hills x0.1, none in mountains, cold x0.3, hot x0.2 |
| Clay pit | 0.00000004 + 0.00000004 per doubling + 0.0013 per satisfied building | ore, industry |  | 1 a cell | forest x0.3, hills x0.3, none in mountains, away from water x0.1, by river x4, by lake x2 |
| Limestone quarry | 0.00000003 + 0.00000003 per doubling + 0.0000011 per satisfied building | ore, industry |  | 1 a cell | forest x0.5, flat x0.02, hills x1, mountains x0.4 |
| Sand pit | 0.000000051 + 0.000000051 per doubling + 0.0037 per satisfied building | ore, industry |  | 1 a cell | barren x3, forest x0.3, hills x0.3, none in mountains, away from water x0.1, by sea x4, by river x3, by lake x2 |
| Tavern | 0.0000045 + 0.0000045 per doubling + 0.000018 per satisfied building | population x2; kept off by heavy industry | 2 population | 1 a cell, 1 a neighbourhood | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Club | 0.000011 + 0.000011 per doubling + 0.00014 per satisfied building | population x2; kept off by heavy industry | 35 population | from 1900, 1 a cell, 1 a neighbourhood | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Sushi hut | 0.00000045 + 0.00000045 per doubling + 0.0000018 per satisfied building | population x2; kept off by heavy industry | 15 population | 1 a cell, 1 a neighbourhood, 6 cells apart, one per 4,000 land cells | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
| Hotel | 0.000037 + 0.000037 per doubling + 0.00075 per satisfied building | population x2; kept off by heavy industry | 65 population | from 1900, 1 a cell, 5 cells apart | barren x0.5, forest x0.3, hills x1, mountains x0.2, cold x0.6, hot x0.8, by river x1.5, by lake x1.3 |
<!-- end table -->

Farms, orchards and works may crowd together, held back only by the room in each cell; logging
camps keep to three per neighbourhood, mines to eight, and ports to one a cell. Six fisheries
within 2 hexes merge into a port in a cell without one, the way any building merges. Factories, mills and mines open mostly by
chance, with only a weak pull towards their own kind, so they spread out across the land while
houses gather into towns. On its turn a ladder puts up its first kind. Once any building has
come up, on a turn, from a supply level or to keep a map's least, it looks at what stands within
2 hexes: if enough of its kind stand there with it, they make the next size up in its cell, as
many pulled down as the merge says, and the new one looks again, up the chain: 9 houses nearby
make a tenement, six tenements a block of flats and six blocks of flats a skyscraper. A home that merges gathers as many people as it houses from the homes up to 2 hexes away,
the smallest first and the nearest first: a block of flats takes 16 houses before it takes a
tenement, so the kind it grew from stays standing while smaller homes are left. Works merge with
their kind up to 2 hexes away: three works make a big one and two big ones a mega one: a big works makes
3.5 times what a small one does and a mega one 2.5 times what a big one does, 8.75 times a small one
(`MERGED_MAKES`). Factories merge as many, three into a big factory and two big ones into a
mega factory, but by recipes of their own, which make 60 and 170 goods to a small one's 20; two ports make a big port and two big ports a mega port. A big works takes at least half
its hex and a mega works the whole hex, pulling down what else stands there. Six blocks of flats in a neighbourhood make a skyscraper, as
houses merge into tenements: a business centre that takes half its hex, worth 10 corporate points,
48 population points and 3 industry points. It gathers its 48 people the same way, from houses
first, then tenements and only then blocks of flats, so the flats around it stay; skyscrapers are
never pulled down for it.

A building that finds no room in its cell spills over: it goes up in the nearest cell, at most 3
cells away, with room for it, land its ladder grows on and nothing the ladder's own caps forbid
there, picked among cells equally near at random by how well their land suits it, so a field
spills onto the plain beside it rather than into the forest. A cell already at its ladder's cap, such as a
church too near another, sends nothing elsewhere.

A hex has room for 6 units. Homes and small shops take 1, many works 2, mines and bigger works
half the hex (3), and steel mills, power plants, mega works, farms, orchards and every other field
the whole hex; fields colour all of it.

### Forests

Forests come and go as the map grows. Each month a forest cell may be cleared: 0.00002 for every
industry point or 6 population points in its neighbourhood, and for every logging camp there
0.001, fifty times as much, times how satisfied the camp is: nothing for a camp that sells
nothing, up to 0.002 at 200%. Open grassland with nothing built on it turns to forest by 0.00004
for every forest cell next to it. A logging camp left with fewer than 3 forest cells in its
neighbourhood closes and another comes up in the nearest cell that suits one, so camps clear their
patch of forest and move on. Wherever a forest comes or goes, the
land weighs again for every ladder.

### Goods and satisfaction

`railroads.sim.economy` lets buildings and stations hand goods out every month, by the goods,
needs and recipes of `railroads.sim.goods`. Buildings need *needs*, each met by one or more goods:
homes need food, and any food good feeds them one for one; canneries need fruit and bakeries
wheat. Towns eat a lot, so they are hard to feed in full, and every farm and bakery a station can
reach is worth having.

Works come in three kinds, by what they do to a load. Multipliers, such as bakeries, butchers and
canneries, make far more food or goods than they take, worth only a little more, so feeding towns
takes many cars and trains. Refiners, such as sawmills, sugar refineries and steel mills, make about
as much as they take, worth about half as much again. Concentrators, such as distilleries and
wineries, take a lot and make a little, worth much more, in a few dense cars. A work is weighed in
doublings: three quarters of those in how many more units it makes (where each unit meets a need on
its own), plus those in how much more they are worth, plus half of those in how many fewer cars
they fill, plus a quarter of those in how far its trade is above $1,330 a month (minus below); a
common work gets about one doubling, a rare one two, an epic one three and a legendary one four. So a bakery bakes three loaves worth two thirds
more from a unit of wheat, and a distillery five units of potatoes into a bottle worth three times
as much. The railway earns on a building's trade, the worth of all it takes and
gives in a month at full output (1850 prices), the same measure for a farm, a works and a power
plant, and its rarity sets how big it may be: up to about $3,300 for a common building, $10,000 for
a rare one, $26,700 for an epic one and more for a legendary one, so one distillery makes two
bottles a month, not a flood of them. Trade counts as an advantage of its own: a building with few
others makes up for them with a bigger trade. Wheat and rice are
what towns grow on: a farm makes the most food for the least money, best baked into bread or fed to
animals, while potatoes, fruit and grapes earn more a month and feed less. Beer is cheap and
plentiful, sake dearer, vodka dearer still and wine the dearest and scarcest; sugar is little and
dear, and a little refined sugar makes a bakery bake half as much again.

The table below is written from the game's own figures by
`tools/readme_tables.py`, as they stand before history changes them (see History below): the supply and demand boards
raise what is made and wanted year by year, and events such as wars and the internet change what
they want. The help
window (H) lists the same.

<!-- table: buildings -->
| Building | Makes a month at most | Must get a month | Bonus goods and boosts a month |
|---|---|---|---|
| House |  | 10 food, 2 heating, 1 building materials, 1 common goods, 1.5 fuel (from vehicles demand 14) | 10 food, 2 heating, 1 building materials, 1 common goods, 1.5 fuel (from vehicles demand 14), 2 work, 1 alcohol, 2 newspapers (from 1600), 0.3 wax, 0.05 cars (from vehicles demand 14), 0.1 appliances (from modern goods demand 15), 1 faith, 0.5 entertainment |
| Tenement |  | 70 food, 14 heating, 10 building materials, 10 common goods, 2.5 luxury goods (from 1700), 15 fuel (from vehicles demand 13) | 70 food, 14 heating, 10 building materials, 10 common goods, 2.5 luxury goods (from 1700), 15 fuel (from vehicles demand 13), 12 work, 10 alcohol, 6 newspapers (from 1600), 3 wax, 0.5 cars (from vehicles demand 13), 1 appliances (from modern goods demand 14), 5 faith, 5 entertainment |
| Block of flats |  | 280 food, 55 heating, 50 building materials, 50 common goods, 12.5 luxury goods (from 1700), 60 fuel (from vehicles demand 1) | 280 food, 55 heating, 50 building materials, 50 common goods, 12.5 luxury goods (from 1700), 60 fuel (from vehicles demand 1), 36 work, 40 alcohol, 2 cars (from era 4), 24 newspapers (from 1600), 5 appliances (from era 6), 15 faith, 25 entertainment |
| Farm | 10 wheat |  | 3 machinery (from machines and tools demand 10), 6 limestone (from stone demand 3), 3 fertiliser (from chemicals and building demand 10), 1.75 fuel (from oil and fuel demand 11) |
| Orchard | 5 apples |  |  |
| Date palms | 5 dates |  |  |
| Orange farm | 5 oranges |  |  |
| Banana plantation | 6 bananas |  |  |
| Sugar field | 2 sugar |  |  |
| Bakery | 70 bread | 23.33 wheat | 3 refined sugar (from 1800), 3 cocoa, 5 chemicals (from era 3), 0.1292 building materials |
| Fishery | 5 fish |  | 12 fuel (from era 2) |
| Sheep farm | 2.1 wool, 1 sheep |  | 11 feed (from farming demand 2), 0.5 machinery (from machines and tools demand 10) |
| Cotton field | 25 cotton |  |  |
| Vineyard | 5 grapes |  |  |
| Coffee plantation (1700) | 20 coffee |  |  |
| Rubber plantation (era 4) | 20 rubber |  |  |
| Beekeeper | 0.6 honey, 3 wax |  |  |
| Incense grove | 10 incense |  |  |
| Trapper | 2 furs |  |  |
| Mink farm (1900) | 2 furs |  |  |
| Silk farm | 13 silk |  |  |
| Cocoa plantation | 5 cocoa |  |  |
| Potato farm (1600) | 6 potatoes |  | 1.75 fuel (from oil and fuel demand 11) |
| Rice paddy | 13 rice |  | 1.75 fuel (from oil and fuel demand 11) |
| Soy field | 6 soybeans |  | 1.75 fuel (from oil and fuel demand 11) |
| Maize field | 13 maize |  | 1.75 fuel (from oil and fuel demand 11) |
| Tea plantation | 3.5 tea |  |  |
| Tofu maker | 40 tofu | 16 soybeans | 0.2623 building materials |
| Miso maker | 40 miso | 7.2 soybeans, 4.4 rice, 2.92 salt | 0.2495 building materials |
| Fish drying shed | 40 dried fish | 16 fish, 4 salt | 0.6647 building materials |
| Cattle ranch | 1.5 cattle, 4 milk |  | 20 feed (from farming demand 2) |
| Pig farm | 3 pigs |  | 20 feed (from farming demand 2), 10 potatoes (from 1600) |
| Chicken farm | 4 chickens, 4 eggs |  | 20 feed (from farming demand 2) |
| Sausage maker (1850) | 150 sausages | 60 meat, 30 salt | 2.542 building materials |
| Flax field | 20 flax |  |  |
| Hop garden | 11 hops |  |  |
| Big sausage maker (1850) | 525 sausages | 210 meat, 105 salt | 8.897 building materials |
| Mega sausage maker (1850) | 1,312 sausages | 525 meat, 262.5 salt | 22.24 building materials |
| Big bakery | 245 bread | 81.67 wheat | 10.5 refined sugar (from 1800), 10.5 cocoa, 17.5 chemicals (from era 3), 0.4523 building materials |
| Mega bakery | 612.5 bread | 204.2 wheat | 26.25 refined sugar (from 1800), 26.25 cocoa, 43.75 chemicals (from era 3), 1.131 building materials |
| Big tofu maker | 140 tofu | 56 soybeans | 0.918 building materials |
| Mega tofu maker | 350 tofu | 140 soybeans | 2.295 building materials |
| Big miso maker | 140 miso | 25.2 soybeans, 15.4 rice, 10.22 salt | 0.8732 building materials |
| Mega miso maker | 350 miso | 63 soybeans, 38.5 rice, 25.55 salt | 2.183 building materials |
| Big fish drying shed | 140 dried fish | 56 fish, 14 salt | 2.326 building materials |
| Mega fish drying shed | 350 dried fish | 140 fish, 35 salt | 5.816 building materials |
| Mine (1700) | 20 coal |  | 6 planks (from wood demand 2), 3 machinery (from machines and tools demand 8), 35 fuel (from oil and fuel demand 11) |
| Iron mine (era 2) | 22.5 iron ore |  | 1.5 machinery (from machines and tools demand 8), 35 fuel (from oil and fuel demand 11) |
| Copper mine (era 4) | 19 copper |  | 35 fuel (from oil and fuel demand 11) |
| Gold mine | 6 gold |  | 35 fuel (from oil and fuel demand 11) |
| Diamond mine | 2 diamonds |  | 35 fuel (from oil and fuel demand 11) |
| Silver mine | 8 silver |  |  |
| Salt works | 36 salt |  | 35 fuel (from oil and fuel demand 11) |
| Clay pit | 45 clay |  | 35 fuel (from oil and fuel demand 11) |
| Limestone quarry | 20 limestone |  | 35 fuel (from oil and fuel demand 11) |
| Sand pit | 15 sand |  | 35 fuel (from oil and fuel demand 11) |
| Oil well (era 2) | 75 oil, 15 gas |  |  |
| Logging camp | 24 logs |  | 3 machinery (from era 3), 17.5 fuel (from oil and fuel demand 11) |
| Port |  |  | 60 fuel (from era 2) |
| Big port |  |  | 120 fuel (from era 2) |
| Mega port |  |  | 250 fuel (from era 2) |
| Factory (1780) | 10 goods | 10 planks, 5 steel (from era 2) | 8 copper (from era 4), 16 paper (from mail and press demand 10), 0.497 building materials |
| Big factory (1780) | 30 goods | 30 planks, 15 steel (from era 2) | 24 copper (from era 4), 48 paper (from mail and press demand 10), 20 rubber (from era 4), 1.491 building materials |
| Mega factory (1780) | 60 goods | 60 planks, 30 steel (from era 2) | 48 copper (from era 4), 96 paper (from mail and press demand 10), 40 rubber (from era 4), 20 plastics (from era 6), 50 machinery (from era 3), 2.982 building materials |
| Cannery (1810) | 200 cans | 60 fruit, 20 steel (from era 2) | 2.56 building materials |
| Textile mill (1780) | 37.5 clothes, 6 luxury goods | 93.75 fibre, 9 silk | 1.131 building materials |
| Furniture maker | 12 furniture | 13.2 planks | 6 wax, 6 leather (from basic goods demand 9), 10 chemicals (from era 3), 0.7261 building materials |
| Tool works (era 3) | 50 tools | 50 steel (from era 2) | 4.027 building materials |
| Winery | 1.8 wine | 14.4 grapes | 3.6 barrels, 0.1619 building materials |
| Barrel maker | 25 barrels | 12.25 planks | 0.2612 building materials |
| Refinery (era 2) | 60 fuel | 60 oil (from era 2) | 0.6916 building materials |
| Chemical works (era 3) | 60 chemicals, 30 fertiliser | 26.4 salt, 26.4 boiler fuel | 15 limestone, 0.9826 building materials |
| Nitrogen works (era 3) | 60 fertiliser | 60 gas (from era 2) | 0.4132 building materials |
| Electronics plant (era 6) | 30 electronics | 14.4 copper (from era 4), 14.4 chemicals (from era 3) | 1.5 silver, 1.749 building materials |
| Car factory (era 4) | 10 cars | 50 steel (from era 2), 25 fuel (from era 2) | 15 leather (from vehicles demand 12), 15 castings (from 1800), 6 tools (from era 3), 30 chemicals (from era 3), 15.42 building materials |
| Crystal glassworks (1700) | 2 luxury goods | 5 glass, 2.5 sand | 0.4353 building materials |
| Piano factory (1820) | 5 luxury goods | 30 planks, 10 castings (from 1800), 10 fibre, 3 chemicals (from era 3) | 1.634 building materials |
| Chocolate factory (1830) | 1 luxury goods | 2.2 cocoa, 1.1 refined sugar (from 1800), 1.1 milk | 0.2006 building materials |
| Gun factory (era 2) | 60 guns | 32.4 steel (from era 2), 16.2 planks | 2.838 building materials |
| Tank factory (era 5) | 12 tanks | 72 steel (from era 2), 100 fuel (from era 2) | 40.85 building materials |
| Aircraft factory (era 7) | 1 planes | 2,000 steel (from era 2), 150 copper (from era 4), 100 fuel (from era 2), 150 chemicals (from era 3), 200 plastics (from era 6), 1,000 castings (from 1800), 250 machinery (from era 3), 50 appliances (from era 6), 200 electronics (from era 6) | 680.6 building materials |
| Steel mill (era 2) | 30 steel | 37.5 iron ore (from era 2), 75 coal (from 1700), 75 gas (from oil and fuel demand 13) | 2.066 building materials |
| Shipyard | 20 goods | 10.8 steel (from era 2), 5.4 planks | 0.9938 building materials |
| Sawmill | 25 planks, 5 wood chips | 25 logs | 3 machinery (from era 3), 20 fuel (from oil and fuel demand 11), 0.1534 building materials |
| Soy sauce brewery | 17 soy sauce | 5.1 soybeans, 5.1 wheat, 2.04 salt | 0.179 building materials |
| Gasworks (era 2) | 60 gas | 20 coal (from 1700) | 0.2455 building materials |
| Potter | 25 pots | 12.5 clay | 0.3799 building materials |
| Tile works | 20 stove tiles | 10 clay, 5 sand, 10 heating | 0.4708 building materials |
| Foundry (1800) | 5 castings | 1.9 iron ore (from era 2), 0.95 sand | 0.2626 building materials |
| Dairy | 70 dairy products | 46.2 milk | 10 chemicals (from era 3), 0.8603 building materials |
| Railway works |  | 15 coal (from 1700), 4 castings (from 1800), 2 tools (from era 3), 5 fuel (from era 2), 5 sand | 6 planks |
| Machine works (era 3) | 25 machinery | 18.75 steel (from era 2) | 1.25 castings (from 1800), 9.375 copper (from era 4), 4.641 building materials |
| Brickworks | 60 bricks | 180 clay | 30 heating |
| Cement works (era 3) | 20 cement | 100 limestone, 30 heating |  |
| Glassworks | 20 glass | 30 sand, 20 heating | 10 limestone |
| Brewery | 20 beer | 10 hops | 10 barrels (from wood demand 4), 10 heating, 0.2904 building materials |
| Distillery (1600) | 5 vodka | 20 potatoes | 5 glass, 0.11 building materials |
| Sake brewery | 10 sake | 20 rice | 0.1183 building materials |
| Tannery | 37.5 leather | 12.5 cattle, 18.75 sheep | 6.25 limestone, 0.9543 building materials |
| Shoe factory (1850) | 12 shoes | 14.4 leather | 6 wax, 0.3557 building materials |
| Plastics works (era 6) | 60 plastics | 21 oil (from era 2), 21 chemicals (from era 3) | 0.9207 building materials |
| Appliance factory (era 6) | 20 appliances | 6.4 steel (from era 2), 3.2 copper (from era 4), 3.2 plastics (from era 6), 1.6 electronics (from era 6) | 1.859 building materials |
| Paper mill (1150) | 60 paper | 11.4 wood chips | 15 chemicals (from era 3), 1.142 building materials |
| Printing works (1600) | 300 newspapers | 60 paper (from 1150) | 3.746 building materials |
| Sugar refinery (1800) | 10 refined sugar | 9 sugar | 6.667 heating, 1 paper (from 1150), 1 limestone, 0.08144 building materials |
| Porcelain works (1710) | 20 porcelain | 42 clay | 5 heating, 0.5189 building materials |
| Butcher (1600) | 60 meat | 3.917 cattle, 9.895 pigs, 15.93 sheep, 42.73 chickens | 2 chemicals (from era 3), 0.5629 building materials |
| Power plant (era 3) | 1,500 electricity | 150 coal (from 1700) | 0.9656 building materials |
| Diesel power plant (era 5) | 3,000 electricity | 600 fuel (from era 2) | 5.03 building materials |
| Gas power plant (era 6) | 3,000 electricity | 400 gas (from era 2) | 2.725 building materials |
| Battery gigafactory |  | 120 steel (from era 2), 120 electronics (from era 6), 200 chemicals (from era 3) | 200 copper (from era 4) |
| Juice works (1870) | 200 juice | 100 fruit, 30 glass, 30 plastics (from era 6) | 20 refined sugar (from 1800), 20 chemicals (from era 3), 2.717 building materials |
| Big juice works (1870) | 700 juice | 350 fruit, 105 glass, 105 plastics (from era 6) | 70 refined sugar (from 1800), 70 chemicals (from era 3), 9.51 building materials |
| Mega juice works (1870) | 1,750 juice | 875 fruit, 262.5 glass, 262.5 plastics (from era 6) | 175 refined sugar (from 1800), 175 chemicals (from era 3), 23.77 building materials |
| Cola bottling plant | 150 cola | 30 refined sugar (from 1800), 30 chemicals (from era 3), 10 coffee (from 1700), 50 glass, 50 plastics (from era 6), 10 steel (from era 2) | 3.286 building materials |
| Big steel mill (era 2) | 105 steel | 131.2 iron ore (from era 2), 262.5 coal (from 1700), 262.5 gas (from oil and fuel demand 13) | 7.231 building materials |
| Mega steel mill (era 2) | 262.5 steel | 328.1 iron ore (from era 2), 656.2 coal (from 1700), 656.2 gas (from oil and fuel demand 13) | 18.08 building materials |
| Big potter | 87.5 pots | 43.75 clay | 1.33 building materials |
| Mega potter | 218.8 pots | 109.4 clay | 3.324 building materials |
| Big tile works | 70 stove tiles | 35 clay, 17.5 sand, 35 heating | 1.648 building materials |
| Mega tile works | 175 stove tiles | 87.5 clay, 43.75 sand, 87.5 heating | 4.12 building materials |
| Big foundry (1800) | 17.5 castings | 6.65 iron ore (from era 2), 3.325 sand | 0.9191 building materials |
| Mega foundry (1800) | 43.75 castings | 16.62 iron ore (from era 2), 8.312 sand | 2.298 building materials |
| Big dairy | 245 dairy products | 161.7 milk | 35 chemicals (from era 3), 3.011 building materials |
| Mega dairy | 612.5 dairy products | 404.2 milk | 87.5 chemicals (from era 3), 7.528 building materials |
| Big gun factory (era 2) | 210 guns | 113.4 steel (from era 2), 56.7 planks | 9.932 building materials |
| Mega gun factory (era 2) | 525 guns | 283.5 steel (from era 2), 141.8 planks | 24.83 building materials |
| Big tank factory (era 5) | 42 tanks | 252 steel (from era 2), 350 fuel (from era 2) | 143 building materials |
| Mega tank factory (era 5) | 105 tanks | 630 steel (from era 2), 875 fuel (from era 2) | 357.5 building materials |
| Big aircraft factory (era 7) | 3.5 planes | 7,000 steel (from era 2), 525 copper (from era 4), 350 fuel (from era 2), 525 chemicals (from era 3), 700 plastics (from era 6), 3,500 castings (from 1800), 875 machinery (from era 3), 175 appliances (from era 6), 700 electronics (from era 6) | 2,382 building materials |
| Mega aircraft factory (era 7) | 8.75 planes | 1.75e+04 steel (from era 2), 1,312 copper (from era 4), 875 fuel (from era 2), 1,312 chemicals (from era 3), 1,750 plastics (from era 6), 8,750 castings (from 1800), 2,188 machinery (from era 3), 437.5 appliances (from era 6), 1,750 electronics (from era 6) | 5,955 building materials |
| Big cannery (1810) | 700 cans | 210 fruit, 70 steel (from era 2) | 8.96 building materials |
| Mega cannery (1810) | 1,750 cans | 525 fruit, 175 steel (from era 2) | 22.4 building materials |
| Big textile mill (1780) | 131.2 clothes, 21 luxury goods | 328.1 fibre, 31.5 silk | 3.959 building materials |
| Mega textile mill (1780) | 328.1 clothes, 52.5 luxury goods | 820.3 fibre, 78.75 silk | 9.898 building materials |
| Big furniture maker | 42 furniture | 46.2 planks | 21 wax, 21 leather (from basic goods demand 9), 35 chemicals (from era 3), 2.541 building materials |
| Mega furniture maker | 105 furniture | 115.5 planks | 52.5 wax, 52.5 leather (from basic goods demand 9), 87.5 chemicals (from era 3), 6.353 building materials |
| Big tool works (era 3) | 175 tools | 175 steel (from era 2) | 14.09 building materials |
| Mega tool works (era 3) | 437.5 tools | 437.5 steel (from era 2) | 35.24 building materials |
| Big barrel maker | 87.5 barrels | 42.88 planks | 0.914 building materials |
| Mega barrel maker | 218.8 barrels | 107.2 planks | 2.285 building materials |
| Big winery | 6.3 wine | 50.4 grapes | 12.6 barrels, 0.5668 building materials |
| Mega winery | 15.75 wine | 126 grapes | 31.5 barrels, 1.417 building materials |
| Big refinery (era 2) | 210 fuel | 210 oil (from era 2) | 2.421 building materials |
| Mega refinery (era 2) | 525 fuel | 525 oil (from era 2) | 6.052 building materials |
| Big chemical works (era 3) | 210 chemicals, 105 fertiliser | 92.4 salt, 92.4 boiler fuel | 52.5 limestone, 3.439 building materials |
| Mega chemical works (era 3) | 525 chemicals, 262.5 fertiliser | 231 salt, 231 boiler fuel | 131.2 limestone, 8.598 building materials |
| Big electronics plant (era 6) | 105 electronics | 50.4 copper (from era 4), 50.4 chemicals (from era 3) | 5.25 silver, 6.121 building materials |
| Mega electronics plant (era 6) | 262.5 electronics | 126 copper (from era 4), 126 chemicals (from era 3) | 13.12 silver, 15.3 building materials |
| Big car factory (era 4) | 35 cars | 175 steel (from era 2), 87.5 fuel (from era 2) | 52.5 leather (from vehicles demand 12), 52.5 castings (from 1800), 21 tools (from era 3), 105 chemicals (from era 3), 53.98 building materials |
| Mega car factory (era 4) | 87.5 cars | 437.5 steel (from era 2), 218.8 fuel (from era 2) | 131.2 leather (from vehicles demand 12), 131.2 castings (from 1800), 52.5 tools (from era 3), 262.5 chemicals (from era 3), 135 building materials |
| Big machine works (era 3) | 87.5 machinery | 65.62 steel (from era 2) | 4.375 castings (from 1800), 32.81 copper (from era 4), 16.24 building materials |
| Mega machine works (era 3) | 218.8 machinery | 164.1 steel (from era 2) | 10.94 castings (from 1800), 82.03 copper (from era 4), 40.61 building materials |
| Big brickworks | 210 bricks | 630 clay | 105 heating |
| Mega brickworks | 525 bricks | 1,575 clay | 262.5 heating |
| Big cement works (era 3) | 70 cement | 350 limestone, 105 heating |  |
| Mega cement works (era 3) | 175 cement | 875 limestone, 262.5 heating |  |
| Big glassworks | 70 glass | 105 sand, 70 heating | 35 limestone |
| Mega glassworks | 175 glass | 262.5 sand, 175 heating | 87.5 limestone |
| Big brewery | 70 beer | 35 hops | 35 barrels (from wood demand 4), 35 heating, 1.016 building materials |
| Mega brewery | 175 beer | 87.5 hops | 87.5 barrels (from wood demand 4), 87.5 heating, 2.541 building materials |
| Big distillery (1600) | 17.5 vodka | 70 potatoes | 17.5 glass, 0.3851 building materials |
| Mega distillery (1600) | 43.75 vodka | 175 potatoes | 43.75 glass, 0.9628 building materials |
| Big sake brewery | 35 sake | 70 rice | 0.4139 building materials |
| Mega sake brewery | 87.5 sake | 175 rice | 1.035 building materials |
| Big soy sauce brewery | 59.5 soy sauce | 17.85 soybeans, 17.85 wheat, 7.14 salt | 0.6265 building materials |
| Mega soy sauce brewery | 148.8 soy sauce | 44.62 soybeans, 44.62 wheat, 17.85 salt | 1.566 building materials |
| Big tannery | 131.2 leather | 43.75 cattle, 65.62 sheep | 21.88 limestone, 3.34 building materials |
| Mega tannery | 328.1 leather | 109.4 cattle, 164.1 sheep | 54.69 limestone, 8.35 building materials |
| Big butcher (1600) | 210 meat | 13.71 cattle, 34.63 pigs, 55.76 sheep, 149.5 chickens | 7 chemicals (from era 3), 1.97 building materials |
| Mega butcher (1600) | 525 meat | 34.27 cattle, 86.58 pigs, 139.4 sheep, 373.9 chickens | 17.5 chemicals (from era 3), 4.925 building materials |
| Big shoe factory (1850) | 42 shoes | 50.4 leather | 21 wax, 1.245 building materials |
| Mega shoe factory (1850) | 105 shoes | 126 leather | 52.5 wax, 3.112 building materials |
| Big plastics works (era 6) | 210 plastics | 73.5 oil (from era 2), 73.5 chemicals (from era 3) | 3.222 building materials |
| Mega plastics works (era 6) | 525 plastics | 183.8 oil (from era 2), 183.8 chemicals (from era 3) | 8.056 building materials |
| Big appliance factory (era 6) | 70 appliances | 22.4 steel (from era 2), 11.2 copper (from era 4), 11.2 plastics (from era 6), 5.6 electronics (from era 6) | 6.507 building materials |
| Mega appliance factory (era 6) | 175 appliances | 56 steel (from era 2), 28 copper (from era 4), 28 plastics (from era 6), 14 electronics (from era 6) | 16.27 building materials |
| Big paper mill (1150) | 210 paper | 39.9 wood chips | 52.5 chemicals (from era 3), 3.997 building materials |
| Mega paper mill (1150) | 525 paper | 99.75 wood chips | 131.2 chemicals (from era 3), 9.992 building materials |
| Big printing works (1600) | 1,050 newspapers | 210 paper (from 1150) | 13.11 building materials |
| Mega printing works (1600) | 2,625 newspapers | 525 paper (from 1150) | 32.77 building materials |
| Big sugar refinery (1800) | 35 refined sugar | 31.5 sugar | 23.33 heating, 3.5 paper (from 1150), 3.5 limestone, 0.285 building materials |
| Mega sugar refinery (1800) | 87.5 refined sugar | 78.75 sugar | 58.33 heating, 8.75 paper (from 1150), 8.75 limestone, 0.7126 building materials |
| Big gasworks (era 2) | 210 gas | 70 coal (from 1700) | 0.8593 building materials |
| Mega gasworks (era 2) | 525 gas | 175 coal (from 1700) | 2.148 building materials |
| Big porcelain works (1710) | 70 porcelain | 147 clay | 17.5 heating, 1.816 building materials |
| Mega porcelain works (1710) | 175 porcelain | 367.5 clay | 43.75 heating, 4.54 building materials |
| Skyscraper |  | 337.5 food, 300 heating, 300 building materials, 150 common goods, 90 luxury goods (from 1700), 180 fuel (from vehicles demand 1), 9 appliances (from era 6) | 337.5 food, 300 heating, 300 building materials, 150 common goods, 90 luxury goods (from 1700), 180 fuel (from vehicles demand 1), 9 appliances (from era 6), 108 work, 6 cars (from era 4), 60 newspapers (from 1600), 20 electronics (from era 6), 12 paper (from 1150), 24 faith, 144 entertainment |
| Car dealer | 50 entertainment | 10 cars (from era 4) | 10 rubber (from era 4) |
| Jeweller | 10 luxury goods | 10 precious metals | 2.305 building materials |
| Mint |  | 100 bullion | 150 copper (from era 4), 1,000 paper (from 1150) |
| Sculptor | 1 luxury goods | 15 limestone | 0.2088 building materials |
| Fashion house (1858) | 4 luxury goods | 0.6 clothes (from 1780), 0.3 shoes (from 1850) | 2 furs, 0.7279 building materials |
| Perfumery (1700) | 4 luxury goods | 30 fruit, 30 chemicals (from era 3), 30 glass | 1.725 building materials |
| Carpet weaver (1700) | 3 luxury goods | 12 fibre | 0.6413 building materials |
| Clock maker (1880) | 3 luxury goods | 6 copper (from era 4), 3 glass | 0.15 precious metals, 0.7019 building materials |
| Mirror maker (1700) | 3 luxury goods | 7.2 glass | 0.15 precious metals, 0.6413 building materials |
| Saddler | 3 luxury goods | 50 leather | 1.213 building materials |
| Manor |  | 60 food, 3 luxury goods (from 1700), 8 alcohol, 6 heating | 2 furniture, 0.5 furs, 3 cola (from food and drink demand 13) |
| Hospital (1850) |  | 185 food, 37 chemicals (from era 3), 40 common goods, 18 heating, 18 glass | 37 wax |
| Space center |  | 200 electronics (from era 6), 50 fuel (from era 2), 200 food | 1 planes (from era 7) |
| Pear Company headquarters |  | 300 electronics (from era 6), 600 food |  |
| Royal palace |  | 120 food, 60 wine, 20 porcelain | 12 furniture, 12 wax |
| World's Fair hall |  | 120 goods, 40 electronics (from era 6), 2 cars (from era 4), 10 luxury goods (from 1700), 1 planes (from era 7), 60 common goods |  |
| Big carpet weaver (1700) | 10.5 luxury goods | 42 fibre | 2.245 building materials |
| Mega carpet weaver (1700) | 26.25 luxury goods | 105 fibre | 5.612 building materials |
| Big clock maker (1880) | 10.5 luxury goods | 21 copper (from era 4), 10.5 glass | 0.525 precious metals, 2.457 building materials |
| Mega clock maker (1880) | 26.25 luxury goods | 52.5 copper (from era 4), 26.25 glass | 1.312 precious metals, 6.142 building materials |
| Big mirror maker (1700) | 10.5 luxury goods | 25.2 glass | 0.525 precious metals, 2.245 building materials |
| Mega mirror maker (1700) | 26.25 luxury goods | 63 glass | 1.312 precious metals, 5.612 building materials |
| Big saddler | 10.5 luxury goods | 175 leather | 4.244 building materials |
| Mega saddler | 26.25 luxury goods | 437.5 leather | 10.61 building materials |
| Military outpost (1800) |  | 20 guns (from era 2), 30 food, 2 cars (from era 4), 10 heating, 30 common goods |  |
| Military base (1800) |  | 60 guns (from era 2), 1 tanks (from era 5), 100 food, 6 cars (from era 4), 30 heating, 90 common goods |  |
| Headquarters (1800) |  | 180 guns (from era 2), 5 tanks (from era 5), 1 planes (from era 7), 300 food, 18 cars (from era 4), 90 heating, 180 common goods |  |
| Airport (1920) |  | 200 fuel (from era 2) | 1 planes (from era 7) |
| Church | 99 faith | 1.2 wax | 1.2 incense, 10 bread, 1 wine, 0.04105 building materials |
| Basilica | 1,230 faith | 20 wax | 12 incense, 30 bread, 3 wine, 0.6213 building materials |
| Cathedral | 2,512 faith | 40 wax | 25 incense, 100 bread, 10 wine, 1.25 building materials |
| St. Peter's Basilica | 2.138e+05 faith, 100 wine, 3,000 bread, 2,000 fish | 120 wax, 70 incense, 5 bread, 2 fish |  |
| Salt mine cathedral | 100 faith, 150 salt |  |  |
| Theatre | 561 entertainment | 6 clothes (from 1780), 3 glass, 3 paper (from 1150) | 3 wax, 1 luxury goods (from 1700), 2.166 building materials |
| Spa resort |  | 60 food, 12 alcohol, 20 luxury goods (from 1700) | 12 beer, 12 newspapers (from 1600) |
| Film studio |  | 30 clothes (from 1780), 20 electronics (from era 6), 30 chemicals (from era 3) |  |
| Amusement park | 1,000 entertainment | 120 food, 60 beer | 4.249 building materials |
| Olympic stadium | 1,000 entertainment | 300 food, 120 beer | 4.967 building materials |
| Tavern | 100 entertainment | 50 alcohol | 50 food, 0.8009 building materials |
| Hotel (1900) |  | 200 food, 40 alcohol | 40 furniture, 5 newspapers (from 1600), 3 luxury goods (from 1700) |
| Club (1900) | 250 entertainment | 50 alcohol | 8 chemicals (from era 3), 1.34 building materials |
| Sushi hut | 250 entertainment | 50 fish, 50 rice | 10 soy sauce, 1.325 building materials |
<!-- end table -->

#### Ports

Ports (`railroads.sim.ports`) have no fixed goods: each draws its own when it goes up. A port of
any size takes its whole cell, its yard and quay filling it: the buildings in the cell when it
comes up from fisheries or merges move to the nearest cell that takes them. Every good
a port can draw has a tier, and every tier a value a month; a port gives or takes as many units of
a good a month as its tier's value buys at the good's base price, and more as the good's supply
grows. An ordinary port draws one good it gives and one it takes, both common or rare, from the
goods already in the game that year: it gives a good made within 300 cells of it less than its
tier's value a month (wheat in farmland makes no sense, coal far from any mine does), and takes
one made there more. Two ports in a neighbourhood merge into a big port that keeps everything
both had and draws one more epic or legendary good to give; two big ports make a mega port, which
draws one more, and whose owner may pick any good of any tier for it to give. Steel is common,
rare and epic; eggs, bread, honey, dried fish, pots, sheep, pigs, cattle, passengers, mail and
newspapers are never drawn.

<!-- table: ports -->
| Tier | Worth a month | Goods, units a month |
|---|---|---|
| Common | $5,010 | wheat 143.1, logs 52.74, potatoes 45.55, rice 100.2, chickens 45.55, milk 28.63, apples 28.63, bananas 28.63, dates 16.98, oranges 28.63, sugar 27.83, fish 21.32, sand 77.08, soybeans 45.55, maize 100.2, tofu 28.63, bricks 6.549, meat 21.32, dairy products 16.98, planks 45.55, wood chips 37.11, coal 77.08, gas 43.57, clay 77.08, limestone 77.08, miso 28.63, cement 6.423, steel 2.505 |
| Rare | $20,040 | refined sugar 182.2, sausages 44.53, fertiliser 174.3, barrels 67.93, salt 182.2, iron ore 182.2, cans 114.5, wool 67.93, grapes 67.93, fuel 97.76, soy sauce 67.93, hops 52.74, glass 42.19, paper 32.85, juice 67.93, oil 111.3, cotton 70.32, flax 52.74, chemicals 42.64, leather 44.53, stove tiles 27.45, copper 29.91, wax 27.45, castings 11.79, incense 44.53, steel 10.02 |
| Epic | $40,080 | rubber 160.3, tea 222.7, plastics 140.6, coffee 364.4, furniture 21.09, beer 135.9, porcelain 54.9, clothes 135.9, sake 135.9, shoes 89.07, electronics 28.63, goods 72.87, vodka 135.9, tools 58.09, wine 62.14, guns 85.28, machinery 8.528, appliances 18.22, luxury goods 6.68, steel 20.04 |
| Legendary | $83,500 | gold 13.92, diamonds 6.68, cars 2.037, tanks 0.835, planes 0.005487 |
<!-- end table -->

A port the player controls can ship goods to another port they control: an ordinary port one
good, a big port two, a mega port four, of any tier. The sending port buys each from trains into
its store, and every month a ship carries two wagons of the era's worth of it, free, to the other
port, which gives it to trains. Ports that merge keep what they shipped and held, ships bound for
them sail to the merged port, and the player keeps their biggest stake in any of them. A port sends 5 passengers a month, about half as many as a block of flats, a big
port 10 and a mega port 20; from 1910 ports burn diesel in their boats like fisheries.

Steel mills, canneries, factories, shipyards and every works are processors: each keeps a stockpile of three
months of every input it uses at most for every building, takes in what reaches it even while it
waits for another input, and works from it. A processor dies out only once nothing has reached it
for thirty years (brickworks, breweries, distilleries, potters, glassworks, textile mills,
coopers, gasworks, tile works, carpet weavers, saddlers, gun factories, sculptors, perfumeries,
chocolate factories and crystal glassworks 250, the other rare crafts 50) and its stockpile is empty, so a steel mill with
coal but no iron stands on. Epic and legendary ones never die out. Nothing is made that has nowhere to go: a building makes only what a
buyer takes, and a processor uses up only the inputs for what it made, so a steel mill with no
one to take its steel keeps its iron ore and coal waiting. Needs are handed out in the order of
the chain, coal, logs and planks, then steel, then wheat, then fruit, then food, then goods, so bakeries
take their wheat and canneries their fruit before houses eat what is left. Within a need, the most
valuable good goes first (`HANDED_OUT`), so meat feeds a house before wheat does. A processor's
second inputs are mostly boosts: a brickworks works on clay alone and makes more with coal, as a brewery on hops, a
bakery more with refined sugar. An input that does not exist yet is left out of
a recipe until its year: a big factory works on steel alone until copper's era (about 1901), and
a mega factory needs machinery only from the third era (about 1873). Breweries take their wheat with the bakeries, distilleries
their potatoes and sugar refineries their sugar before houses eat what is left. Homes burn
logs, coal, gas (from the second era) or electricity for heating, logs only until the ninth level of coal
demand, about 1890 (`DROPS`), and want diesel fuel for their cars as a need of its own; chemical works burn coal, oil
or gas as boiler fuel, and coal, diesel and gas power plants burn coal, diesel fuel and gas into
electricity, 3,000 units a month each (`POWER_PLANT_OUTPUT`), whatever they burn. Electricity goes
only by wire (`WIRED`): a power plant hands it out as heating to the buildings around it like any
good, the nearest first and further (`WIRED_SHARES`), but no station gathers or stores it, so no train carries it; bringing a
power plant its fuel warms the town around it. Faith and entertainment go the same way, from the
churches and venues that make them to the homes around, and so does work, which every building but
homes and churches makes by how satisfied it is, all of it at 100% (`WORK_MADE`). Faith,
entertainment and planes belong to no supply or demand tile, so
what they are worth and how much of them is made and wanted never change (`UNTILED`): an aircraft
factory always builds one plane a month. A station hands out the dearest heating first, as it
does for every need. Cattle ranches and sheep farms eat a lot of wheat, alongside the bakeries and
breweries, and their cattle and sheep go to tanneries and butchers. A butcher cuts from every
animal its worth in meat, three times over (`MEAT_WORTH`): twelve units from a head of cattle, seven
and a half from a pig, four and a half from a sheep and two from a chicken. A tannery makes three
leather from a head of cattle and two from a sheep. Meat feeds houses like any
food, and so do chickens as they are. Furs are no luxury goods for homes: they trim a fashion
house's coats, making it make up to half as much again, and warm a manor as a bonus.

Buildings hand out what they make on their own first, everywhere on the map, the nearest first,
up to 6 cells away (`LOCAL_REACH`), or 8 for goods that go only by wire (`WIRED_REACH`), and only
what is left goes to a station; a station that track
doesn't join to another gathers and hands out nothing. Goods handed out on their own earn the
player nothing.

What a building needs comes in two lists, what it must get and its bonus goods. A home must get
food, heating, building materials (any of bricks, cement, glass and limestone) and common
goods, a tenement and a block of flats luxury goods too, every home diesel fuel once the vehicles
tile opens cars for it, and a skyscraper appliances besides (`HOME_MUSTS`); it wants as much again
of each as a bonus, and everything else it wants is a bonus: drink of any kind, faith,
entertainment and the rest (`HOME_BONUSES`). A skyscraper houses as many people as three blocks of
flats and takes what they do, but no drink, and as much again heating, building materials, luxury
goods and appliances for the offices on its other floors. Other buildings take every special
resource (iron ore, copper, gold, diamonds, oil, salt, grapes, coffee, rubber, incense), beer,
newspapers and furniture as bonus goods (`BONUS_NEEDS`), and everything else they need they must
get. Churches make faith from wax, and more with incense, bread and wine; taverns and clubs make
entertainment from alcohol, any of beer, wine, vodka and sake, a tavern more with food and a club
with a little chemicals; sushi huts from a lot of fish and rice, more with soy sauce; theatres
from clothes, glass and paper, more with wax and luxury goods; amusement parks and Olympic stadiums
a great deal of it. Each makes about twice the worth of what it must take, and hands it out to the
homes around it as a bonus good. Coffee and tea both meet the need for hot drinks of tenements,
blocks of flats and skyscrapers. Tofu, miso and dried fish are processed food, made in towns of 4
people from soy, from soy, rice and salt, and from fish and salt. Hovering the icon of such a
category names what is in it. Wherever a window shows a good that belongs to
categories, their small icons stand beside its own, at most two: food and fruit beside an apple,
heating and boiler fuel beside coal; pointing at one says what is in it.
A building's satisfaction weighs what it must get by how much each need matters to it: its needs
in order of importance (`NEED_RANKS`) count 8, 5, 3 and 2, by the Fibonacci numbers, and every one
after them 1 (`RANK_WEIGHTS`), so a house weighs its food 8, heating 5, building materials 3 and
common goods 2. Its satisfaction is the share it got of each, so weighed, raised by 30% of itself
for each bonus good it got all of, and that share of 30% for part of one, so bonus goods count
only as much as the demands are met. A house that gets all it must have is at 100%, with all its
drink at 130%, and with half its newspapers on top at 145%; one with its food and heating but no
building materials or common goods is at 72%, and one that gets only its drink at 0%: a home with
no food at all is unsatisfied whatever else it got. Homes want twice what they must have: a house
must eat 6 a month and takes 6 more as a bonus good. What buildings must have is handed out first,
to every building within reach, both by buildings on their own and by stations, and only then any
bonus, the second half of what homes want among it, so the homes nearest a station or a farm
don't thrive while those further off go short. A train unloading hands out at once only what the buildings around were left short
of last month after the goods handed out on their own, so a train never takes a local
supplier's place. A building
that makes things counts what it gave away alongside what it got, and processors are judged on
what they actually make, not on what they could.

Processors have boosts that raise what they make, and bonus goods only for what they build
with: a steel mill needs its iron ore to make steel, and every works but those that make building
materials (brickworks, cement works and glassworks) takes a unit of them a month for
each $33,400 of its trade (`TRADE_A_MATERIAL`) as a bonus good that raises its satisfaction but
not what it makes. A building whose every need is a bonus good keeps them as demands, since
they are all it is for: a jeweller demands its gold and diamonds. The hex details show what each
building got of what it must have and of its bonus goods apart, with its satisfaction as a
percentage.

Satisfaction goes wherever it counts with no ceiling: a building at 145% breeds as if it had
1.45 times its points, against once at 100%. A building is unsatisfied at 0%,
short below 50%, content from 50% and thriving from 100%, as the Satisfaction lens colours them;
the ground under served buildings has a warm glow, the brighter the more satisfied, and the status bar names the hovered cell's satisfaction. Holding Shift over the map,
or turning on the Satisfaction lens above the minimap, tints the land under every building that
trades by how much of all its cell's buildings want they get, each counting by how much it wants:
green from 100%, yellow from 50%, orange below that and red at 0%. A cell in which some building
gets nothing at all is edged in dark red. Buildings that neither need nor make anything get no
tint.

Factories gather into districts: industry nearby draws more of them, so three meet and merge
into a big factory and two of those into a mega factory. On Poland with the stand-in player
that gives about 100 factories and 20 big factories in 1850, and some 280 factories, 40 big and 5
mega factories by 2050.

Farms and every other grower of food (fields, orchards, groves, plantations, vineyards, beekeepers
and animal farms, but not the works that make food from what they grow, nor fisheries) with 7 or
more population points in their neighbourhood are pulled down, and none grow
there, so they ring towns rather than standing in them. On grassland farms, orchards, date palms, bananas,
orange farms and sugar fields are ten times as likely. Bakeries open in towns, one to a
neighbourhood, a little likelier the more people live around.

### Rare resources and eras

Rare resources (`RESOURCES` in `railroads.sim.ladders`) come up where the land suits them, as every
raw producer does: gold and diamonds on mining land, in mountains and the hills beside them; oil
under plains and low hills away from water, most under deserts; salt on sea coasts and by lakes, in
hills and in mountains; cotton on hot open plains; coffee on hot hills; rubber in the jungle; and
incense in hot deserts. A map without the land for one has none. What they give are bonus goods to
the buildings that use them as they are, such as salt and coffee for homes or incense for churches,
and demands to the processors that work them up.

Other works open anywhere by chance, a little likelier where people and industry are, whether
or not their inputs are near, so their inputs usually have to be brought from far away. But a
works, a church or a venue, opens only once something on the map makes each of its main inputs
(boosts are no main input): a winery needs a vineyard somewhere, a church a beekeeper, a sushi hut
a fishery and a rice paddy. Only the land, then, decides
where a chain can start: no grapes, no wine. Only
the people around decide what a place can hold, by one ladder of town levels (`TownLevel`), the
population points in its neighbourhood: a village from 2, a town from 15, a city from 35, a big
city from 65 and a metropolis from 100. Bakeries, butchers, dairies, potters, tofu and miso makers, fish
drying sheds, brewers, distillers, sake brewers, shoe factories and taverns need a village;
chocolate makers, saddlers, sushi huts, sculptors, sausage makers, tile works and carpet weavers a town, as a
church does; perfumeries, crystal glassworks, mirror and clock makers, clubs and manors a city;
jewellers, piano factories, mints, fashion houses, hotels, theatres, hospitals, airports and car
dealers a big city; the World's Fair, the film studio, the amusement park and the gigafactory,
by the biggest town, a metropolis. Ports need no people, only water. Sake breweries open only once rice
grows on the map. Chemical, nitrogen, plastics, appliance and electronics works need 4 industry
points nearby, tool and machine works 3, and car, tank and aircraft factories 9.
Heavy industry keeps out of towns: its chance is divided by one plus the people around it, and
its heavy industry points keep homes, farms, offices and churches away. A map holds only a few
jewellers and car dealers:
one jeweller per 26,000 land cells, one car dealer per 16,000. Power plants go up as the map
wants electricity (`railroads.sim.power_plants`): coal ones with the third era (about 1873),
diesel ones with the fifth (about 1933) and gas ones with the sixth (about 1957). Once a year, if the plants standing would make less than the electrified homes
and factories want, one more goes up, by whichever of the 12 biggest towns with no plant within 6
cells has the most of a plant's fuel made within 10 cells, burning that fuel, or by the biggest of
them burning coal where none has any. Levels of the oil and fuel tile draw power plants too, each kind
once it has opened and something on the map makes its fuel. Coal plants count as 5 industry points and the others as 4,
so factories gather around them. A map has only a few printing
works too, one per 20,000 land cells, each printing up to 300 newspapers a month from paper. Jewellers also keep at least 10
hexes from one another, so they spread over the towns rather than clumping in one. Mints, piano factories and fashion houses keep 10
hexes apart too; chemical works, refineries, car factories and electronics plants are only capped
by land, one per 20,000, 10,000, 40,000 and 30,000 land cells.

Goods, and the works and needs that use them, arrive with their era (see History);
only a few buildings, such as hotels (1900) and airports (1920), keep a year of their
own. Cars for a good can be added to a train once
that good exists.

### The military

Outposts open from 1800 anywhere off the mountains, six times likelier in the forest, and breed
from there, a little faster the more military points are around. Every map also gets 1 to 3
hidden patches of military ground, 10 to 18 cells each and far apart (`railroads.mapgen.garrisons`), and a
game that begins after 1800 starts with one base and two outposts on each patch besides those
(`muster_garrisons` in `src/railroads/mapgen/seeding.py`). Three outposts in
a neighbourhood become a base and two bases a headquarters. They are
judged on what they get like any other building, so a garrison that is kept supplied grows far
faster than one left alone, though one left without supplies never dies out. Each military point sends and wants 2 passengers and a piece of mail
(outpost 3, base 9, headquarters 18). Soldiers want guns, food, heating and common
goods (outposts 35, 36, 6 and 24 a month, bases 110, 108, 18 and 72, headquarters 300, 324, 54
and 200), cars from the fourth era, tanks from the fifth and planes from the seventh (outposts 3
tanks and no planes).

Gun factories open from 1800 where there is industry, one per 26,000 land cells. Tank factories open with the fifth era (about 1933) and aircraft factories with the seventh
(about 1974), one per 40,000 land cells each. Airports open from 1920 in big cities,
one per 20,000 land cells; each sends and wants 120 passengers and 60 pieces of mail.

### Novelties

Some games get one-off buildings the others never see (`railroads.sim.novelties`). When a game
starts its seed picks 2 or 3 of them on a place with Poland's land, about 121,000 cells, and more
or fewer as the land is bigger or smaller, counting the whole place with the lots for sale, not
only the quarter a game starts on. Nothing is weighed cell by cell: once a year each picked
novelty whose era has come rolls a 15% chance, and only then looks for a free hex by its own
rules, trying again the next year if none fits. Each fills a whole hex, appears once, and wants
and sends only goods the game already has, in vast amounts. The growth window lists the game's
picks under its buildings, each with its chance and, where none can come up now, why.

| Novelty | From | Where | Wants each month | Sends |
|---|---|---|---|---|
| Royal palace | 1850 | by the biggest town, best on a hill or a river | 200 food, 50 wine, 20 porcelain, 20 furniture, 20 wax | 45 passengers |
| Salt mine cathedral | 1850 | in hills or mountains | | 200 salt, 120 passengers |
| Spa resort | 1850 | hills beside a river or lake | 100 food, 20 wine, 20 beer, 20 newspapers | 60 passengers |
| World's Fair hall | 1880 to 1940 | by the biggest town, once it is a metropolis (100 population points nearby) | 200 goods, 100 glass, 100 steel | 150 passengers |
| Film studio | 1920 | by the biggest town, once it is a metropolis (100 population points nearby) | 50 chemicals, 50 clothes, 30 electronics (from 1960) | 40 passengers |
| Amusement park | 1950 | by the biggest town, once it is a metropolis (100 population points nearby) | 200 food, 100 beer, 50 fuel | 160 passengers |
| Space center | 1960 | anywhere on flat land, 20 times likelier within 10 hexes of military ground | 300 electronics, 1,000 fuel, 300 food | 75 passengers |
| Pear Company headquarters | 1980 | once a skyscraper stands, as near as it can to the one with most people around | 500 electronics, 1,000 food | 150 passengers |
| Battery gigafactory | 2030 | by the biggest town, once it is a metropolis (100 population points nearby) | 300 copper, 300 chemicals, 200 electronics, 200 steel | 40 passengers |

Olympic stadiums are apart from the pick. In every real Summer Games year (1896 to 1912, 1920 to
1936, 1948 to 2016, 2021, then every four years) a map hosts one with a 5% chance on Poland's land,
scaled by the place's whole land up to 50%. The stadium goes up on the free hex nearest the biggest town
that has not hosted yet, at least 10 hexes from every earlier host, and wants 300 food and 120 beer
and sends 400 passengers.

Railway works are apart from the pick too: from 1855 a map gets two or three, scaled by its land,
one a year at most with a 15% chance, each by the biggest town no other stands near, a town within
three hexes of one of the player's stations counting five times its people (`STATION_PULL`).

Some works are so big that they too fill a whole hex: car, tank and aircraft factories, steel
mills, every mega works, refineries, power plants, shipyards and airports, which need room for their runway.

### History

The world moves on through the game's two hundred years (`railroads.sim.events`, with what it does
to one map in `railroads.sim.happenings`).

Supply and demand grow by tiles (`railroads.sim.tiles`). Every good belongs to a tile, such as
coal, farming or vehicles, and every tile stands on two boards: supply, how much of its
goods buildings make, and demand, how much of them homes, shops and everything else people use
want. From 1804 every year two supply tiles and one demand tile go up a level on 1 January, the
lowest in the years before play. In play the game waits as a year turns: the supply and demand
screen shows every tile as a card, with what its next level adds and on demand who it lets take
what; the player picks two production cards and confirms, the board slides away to consumption,
and they pick one there and confirm. The same two boards can be looked at any time (Y). No tile can be more than two levels above the lowest on its board.
The game is balanced for 1850 (`BENCHMARK_YEAR`): every tile makes, is wanted and earns its base
at the levels it has then when the lowest always go up (`BASE_LEVELS`), and a tile that comes
later at the levels it comes at. Each level above adds a flat share of that base, not compounded:
on supply its period's share, growing from about 5% a level after 1850 to about 29% after 2000
(more for tiles that come later, up to 55% for modern goods), so that every tile's buildings make
about five times their base by 2050; on demand the same share every level, 31% for most tiles up
to 67% for modern goods, about five times its base by 2050. Every price then falls from its base in
1850 to about a fifth of it in 2050. Each level below the base takes away a small share
(4% on supply, 7–9% on demand), so before 1850 tiles make and are wanted about two thirds of it
at about the base price. Supply raises only what buildings make and demand only what they take: a
works that takes 100 and makes 50 takes 100 and makes 75 at +50% supply of what it makes, and
takes 125 and still makes 50 at +25% demand for what it takes.

Every level a supply tile goes up, picked or not and in the years before play too, also puts up
buildings drawn from its pool, the makers of its goods (`SUPPLY_ORDERS`), each in a cell drawn by
its chances there, as a yearly top-up is: three farms and one of every other tile, none for
passengers. How likely each kind is to be drawn is set by hand, in percent
(`Orders.odds`). Only what is open comes up: a kind whose era, year or demand level has not come,
whose main inputs nothing on the map makes, which has no land or room left for it, or whose orders
history ended (the printing works once the internet comes in 1995) leaves its odds to the others in
the same proportions. A kind that newly opens is put up for sure by its tile's next level.
Coal puts up a mine every level until it winds down at coal supply level 31, about 2000; from
then on every level closes two mines and makes less coal, so it earns more. Land bought gets a
quarter of what levels put up, as of its top-ups. A tile's card tells what its next level puts
up or closes, and the (?) on it the odds of every building on this map.

Once every supply tile reaches an era's level, the era comes with its generation of wagons and new
tiles, on both boards at the lowest level there: oil and fuel and steel and metals at level 9
(1843 when the lowest always go up), machines and tools and chemicals and building at 14 (1873),
copper and rubber and vehicles at 18 (1901), tanks, goods of the vehicles tile, at 22 (1933), modern goods at 25
(1957), and planes with the last wagons at 27 (1974). A good, the buildings that make it and those there only
to buy it, such as car dealers, come into the game with its era, not in a year of their own, and
the news of an era names them. A game that begins later starts on the boards the world
grew to by then, every year the lowest tiles.

A demand tile's levels also bring new buyers (`UNLOCKS`): at wood 2 coal mines take planks for
pit props, at farming 2 cattle ranches, pig, chicken and sheep farms take wheat for feed, at ore
and stone 3 farms take limestone, at wood 4 breweries take barrels, at
machines and tools 8 coal and iron mines take machinery to dig up to half as much again, at 10
farms and sheep farms take machinery, at chemicals and building 10 farms take
fertiliser to grow up to half as much again, and at oil and fuel 11 farms, mines, quarries, pits,
logging camps and sawmills take diesel fuel. Chemical works leave half a unit of fertiliser over
every unit of chemicals they make.

Dated events change what is wanted, made and paid while they last, or for good:

| Year | Event | What changes |
|---|---|---|
| 1854 | The telegraph | newspapers wanted +100% |
| 1873 | The Long Depression | luxuries, furniture and wine -30% for 6 years |
| 1882 | Electric light | homes stop wanting wax (they took it as a bonus); churches, theatres and the royal palace keep it; electricity wanted +20% |
| 1914 | The Great War | guns and steel x2, luxuries and wine -40%, passengers +50%, ports take guns, for 5 years |
| 1920 | Radio | newspapers -15%, electricity wanted +20% |
| 1929 | The Great Depression | everything but food, common goods and heating -30% for 4 years |
| 1939 | The Second World War | guns, tanks, planes and steel x2, luxuries, wine and cars -50%, passengers +50%, ports take guns, for 7 years |
| 1955 | Television | newspapers -50%, appliances +30%, electricity wanted +50% and costs +25% |
| 1973 | The oil crisis | oil wells make half as much, oil and diesel fuel earn and cost twice as much, for 2 years |
| May 1981 | The Pope is shot (17:17, 13 May) | passengers getting off in the town of St Peter's earn +300% for 12 months |
| 1989 | The Iron Curtain falls | on maps of the old Eastern Bloc only: cars, electronics and appliances +30% |
| 1995 | The internet | newspapers -30%, electronics +30% |
| September 2001 | September 11 | the two skyscrapers with the most people around are pulled down |
| April 2005 | John Paul II dies (21:37, 2 April) | passengers getting off in the town of St Peter's earn +500% for 12 months |
| 2007 | Smartphones | nobody wants newspapers any more; electronics +50% |
| 2008 | The financial crisis | homes want half the food and a fifth less of everything else, for 2 years |
| 2020 | The pandemic | passengers -80%, mail +50%, for 3 years |
| 2030 | Electric cars | fuel -40%, electronics +20% |
| 2040 | Goodbye to coal | coal power plants burn half as much coal for the same power |

A war does more. The year before it two new patches of military ground go up, each with a base
and two outposts; while it lasts the military grows 11 times as fast; as it begins two gun
factories open by the biggest towns, four on a map with no port; and as it ends half the military
buildings are pulled down.

The player hears of each event in a news card among the monthly summaries, which opens its story
and what it changes; wars, crises, the pandemic and September 11 also stop the game in a window
until the player has read them. Goods made for the first time (tools and machinery with the third era, cars
with the fourth, electronics with the sixth and so on) get a card too.

### Owning buildings

Shares of any building that makes something can be bought and sold from the hex details: farms,
mines, mills, works and factories, but no homes, shops, churches or military. Every building is
1,000 shares, traded 100, 200 or 600 at a time, and 100 shares are a tenth of what it makes. A bought
building pays nothing of its own: the player's part of what it makes goes into the stations
around it before anything is handed out, and the stations buy it from the player at the market
price as it goes in; it then pays freight like any cargo when buildings take it out of a
station, the one it went into or another a train carried it to. A train of the player's waiting
at the station for a full load gets as much of it as it has room for before the station hands
any out, the train that came first filling up before the next. Where the player controls a building, the shares drawer has a Reserved goods switch:
their part of what it makes then waits at the stations for their trains alone and is never
handed out to the buildings around, and trains load it before anything else there. A building
with no station near pays nothing. A station hands what it has to the player's own buildings before anyone else's,
however far within its reach they stand, and the homes sharing their cell get none of it until they are served:
the player's part of a building with shares, all of it once they control it, and what they must have before any bonus, theirs too. A whole building costs ten years of all it makes at full output when it
was fully satisfied over the last quarter, two thirds of that at none and
twice at 200%, and shares sell at the price they buy at, so raising a building's satisfaction
raises what its shares fetch; shares can be sold only five years after they were bought, so the
way to earn on them is to buy into a building that struggles and make it work. With
60% of a building's shares the player controls it; past that, more shares only raise their part of
what it makes. A gold dollar hangs over every building the player owns
shares of, a bigger one over those they control. A building moved aside for track, a station, a platform or a facility goes up again
nearby with the player's shares in it. One pulled down (a farm crowded out by a town, a logging
camp whose forest is gone, anything cleared for a merged works or by the bulldozer, or a building
moved aside with nowhere to go) comes down for good, the player's shares in it with it, and one that merges
into a bigger building (three factories into a big factory) passes its shares on to the bigger
one.

Engines (`railroads.sim.trains`) are real models under their own names and come in lines. Pioneers,
from the first steam engine on rails in 1804, each a little better than the one before, lead up to
the Stephenson Planet, the engine the game is balanced around: three cars at 55 km/h for $11,000.
Every engine from the Planet on costs $5 a point of power, in whole thousands, or whole five
hundreds under $10,000; the maglev, priced apart, costs $2,500,000. Power is 2,189, the Planet's,
times the mean of three figures, each taken against the Planet's:

- economy: its pull in tonnes times one plus 0.3 of the natural log of one plus its cars, over what
  a cell costs it to run, for an electric with $35.71 more for its share of the wires' upkeep;
- work: its pull times the mean of its top speed and its speed pulling all it can;
- quickness: that mean speed, times one plus 0.22 of the natural log of one plus a fifth of its range
  past 13 cells (200 cells for an electric), times one plus a tenth of the natural log of 12 over
  the seconds it takes to full speed.

Every engine costs a set amount to run a cell, the same loaded or empty and in every year, paid for
the way to its next stop as the train sets off. From the fifth era on it follows the real engine's
power over its speed, from $20 for the AEC railcar to $240 for Union Pacific's gas turbine. An
electric costs what a diesel of its day pulling as much would, less $35.71, its share of the
$50 a month each cell of wires costs with five trains on a line of 100 cells, each running 28 cells
a month, but at least $10: so
a train under wires is cheap to run, while the wires cost the same however many trains use them. Every engine
also has a crew, paid every month whether it runs or stands (`CREW`, `CREW_WAGES`): 2 people on a
light engine or a regional unit, 3 on a general one, 5 on a heavy freight engine and 6 on an express
or the maglev, each paid $40 a month in the first era, $50 in the second, then $75, $100, $150,
$200 and $300 in the seventh, so a train standing in a queue or waiting for a load costs too, and a
big crew pays only where the goods come fast enough to fill its train. Steam
engines run on coal, except the General and the Empire, which run on wood as the real ones did, diesels on diesel
fuel, Union Pacific's gas turbine on heavy oil, electrics and the maglev on electricity; what an
engine runs on decides how far it goes and how long it stands for fuel. Engines that burn fuel carry only so much, so a train
can't set off for a stop further than its range: the first steam engines run only 4 to 12 cells, the
Planet 21, and lines need stations to take on fuel along the way; electrics run as far as the
wires go. An engine that burns fuel stands at every station it stops at while it takes it on
(`REFUEL_SECONDS`): a steam engine 5 seconds of play at normal speed and 1 more for each car behind
it, a diesel or the gas turbine 2 and half a second more for each; a train waiting for a load
fuels meanwhile. Electrics and the maglev never stand for fuel.

Each line has a job. Light engines are cheap to buy and run and up to speed in 3 seconds or less,
but pull one to four cars and about half a train of coal of their length, and a load slows them
most: for short lines with many stops. Regional units are as quick off the mark and carry only
passengers and mail, in one to three coaches, those of a unit of several cars, such as the EN57,
being the unit itself, and their passengers pay one and a half times the fare: for
small towns. The electric ones, from the Red Car on, are a cheap way to build up an electric
network bit by bit. Heavy freight engines pull full trains of coal, and a load slows them less than
the Planet, but steam and diesel ones take 22 to 50 seconds to get up to speed and cost a lot to
run: for bulk goods. Express engines run fast, so they pay on long lines; they carry only passengers
and mail, and their passengers pay twice the fare, ten times on the maglev, while mail pays as on
any train; they always lead with a dining car that carries nothing but weighs and costs its trips
like any other car.

Each line gets better engines as its supply tiles grow, up to a 431 km/h maglev and a Chinese
electric of 24 axles pulling 1,780 t. Once open, an engine stays for sale; the Buy
screen shows first the two newest of each line, on plain track and on wires, and the rest under All.
A train is slowed by what its cars weigh
against the most its engine pulls, in tonnes: at that most a general engine runs at half its top
speed, a heavy freight one and an express at 70%, a light or regional one at 40% and the maglev,
floating over its guideway, at full speed. An express or a regional unit pulls all its coaches full
of its newest cars, with little to spare.

An engine goes on sale once its supply tile reaches its level on the supply and demand boards: the
pioneers by turns with coal and passengers, steam and heavy freight engines with coal, the General
with wood, expresses with passengers, light engines and the regional units that burn fuel with
farming, electric regional units with basic goods, other diesels with oil and electrics with
copper. The table gives that tile and level, the year the real one was first built, and links
the real engine (`railroads.ui.engine_origins`); the models
are our own.

<!-- table: engines -->
| Engine | Class | First built | For sale from | Power | Speed | To full speed | Cars | Price | Costs a cell | Range | Drawn after |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Penydarren steam wagon | pioneer | 1804 | coal supply level 1 | steam | 15 km/h | 45 s | 1 | $460 | $5.20 a cell, crew of 3 | 4 cells | [Penydarren locomotive, 1804](https://en.wikipedia.org/wiki/Penydarren_(locomotive)) |
| Catch Me Who Can | pioneer | 1808 | passengers supply level 3 | steam | 12 km/h | 43 s | 1 | $690 | $5.20 a cell, crew of 3 | 5 cells | [Catch Me Who Can, 1808](https://en.wikipedia.org/wiki/Catch_Me_Who_Can) |
| Salamanca | pioneer | 1812 | coal supply level 4 | steam | 12 km/h | 42 s | 1 | $920 | $5.20 a cell, crew of 3 | 6 cells | [Salamanca, 1812](https://en.wikipedia.org/wiki/Salamanca_(locomotive)) |
| Puffing Billy | pioneer | 1813 | passengers supply level 5 | steam | 15 km/h | 40 s | 1 | $1,150 | $5.20 a cell, crew of 3 | 7 cells | [Puffing Billy, 1813](https://en.wikipedia.org/wiki/Puffing_Billy_(locomotive)) |
| Locomotion | pioneer | 1825 | coal supply level 6 | steam | 18 km/h | 38 s | 2 | $1,840 | $10.60 a cell, crew of 3 | 8 cells | [Locomotion No. 1, 1825](https://en.wikipedia.org/wiki/Locomotion_No._1) |
| Rocket | pioneer | 1829 | passengers supply level 7 | steam | 24 km/h | 36 s | 2 | $2,760 | $10.60 a cell, crew of 3 | 10 cells | [Stephenson's Rocket, 1829](https://en.wikipedia.org/wiki/Stephenson%27s_Rocket) |
| Lion | pioneer | 1838 | coal supply level 8 | steam | 27 km/h | 35 s | 2 | $3,680 | $10.60 a cell, crew of 3 | 12 cells | [LMR 57 Lion, 1838](https://en.wikipedia.org/wiki/LMR_57_Lion) |
| Novelty | light | 1829 | farming supply level 8 | steam | 45 km/h | 3 s | 1 | $4,500 | $6.00 a cell, crew of 2 | 13 cells | [Novelty, 1829](https://en.wikipedia.org/wiki/Novelty_(locomotive)) |
| Adler | light | 1835 | farming supply level 9 | steam | 50 km/h | 3 s | 1 | $6,000 | $7.50 a cell, crew of 2 | 14 cells | [Adler, 1835](https://en.wikipedia.org/wiki/Adler_(locomotive)) |
| Furness Coppernob | light | 1846 | farming supply level 10 | steam | 50 km/h | 3 s | 2 | $7,500 | $9.60 a cell, crew of 2 | 15 cells | [Furness Railway No. 3 Coppernob, 1846](https://en.wikipedia.org/wiki/Furness_Railway_No._3) |
| Stephenson Planet | general | 1830 | coal supply level 10 | steam | 55 km/h | 12 s | 3 | $11,000 | $13.40 a cell, crew of 3 | 21 cells | [Planet, 1830](https://en.wikipedia.org/wiki/Planet_(locomotive)) |
| Metropolitan A Class | light | 1864 | farming supply level 12 | steam | 60 km/h | 3 s | 2 | $9,500 | $11.60 a cell, crew of 2 | 16 cells | [Metropolitan Railway A Class, 1864](https://en.wikipedia.org/wiki/Metropolitan_Railway_A_Class) |
| The General | general | 1855 | wood supply level 12 | steam | 90 km/h | 11 s | 4 | $16,000 | $20.40 a cell, crew of 3 | 25 cells | [The General, 1855](https://en.wikipedia.org/wiki/The_General_(locomotive)) |
| LNWR DX Goods | heavy freight | 1858 | coal supply level 12 | steam | 45 km/h | 50 s | 4 | $13,000 | $24.40 a cell, crew of 5 | 20 cells | [LNWR DX Goods, 1858](https://en.wikipedia.org/wiki/LNWR_DX_Goods_class) |
| GNR Stirling Single | express | 1870 | passengers supply level 13 | steam | 135 km/h | 12 s | 4 + dining car | $42,000 | $22.60 a cell, crew of 6 | 30 cells | [GNR Stirling 4-2-2, 1870](https://en.wikipedia.org/wiki/GNR_Stirling_4-2-2) |
| Midland Railway 158A | general | 1866 | coal supply level 14 | steam | 85 km/h | 10.5 s | 4 | $18,000 | $24.00 a cell, crew of 3 | 28 cells | [Midland Railway 158A, 1866](https://en.wikipedia.org/wiki/Midland_Railway_156_Class) |
| V&T No. 13 Empire | heavy freight | 1873 | coal supply level 14 | steam | 60 km/h | 45 s | 5 | $19,000 | $25.20 a cell, crew of 5 | 30 cells | [2-6-0 Mogul (V&T No. 13 Empire, 1873)](https://en.wikipedia.org/wiki/2-6-0) |
| Lehigh Valley Consolidation | heavy freight | 1866 | coal supply level 15 | steam | 65 km/h | 42 s | 6 | $31,000 | $43.60 a cell, crew of 5 | 40 cells | [2-8-0 Consolidation, 1866](https://en.wikipedia.org/wiki/2-8-0) |
| Prussian T 3 | light | 1882 | farming supply level 16 | steam | 40 km/h | 3 s | 3 | $11,000 | $20.60 a cell, crew of 2 | 18 cells | [Prussian T 3, 1882](https://en.wikipedia.org/wiki/Prussian_T_3) |
| LB&SCR Gladstone | general | 1882 | coal supply level 16 | steam | 90 km/h | 10 s | 5 | $19,000 | $30.00 a cell, crew of 3 | 32 cells | [LB&SCR B1 class No. 214 Gladstone, 1882](https://en.wikipedia.org/wiki/LB%26SCR_B1_class) |
| Sierra Railway No. 3 | general | 1891 | coal supply level 17 | steam | 80 km/h | 10 s | 5 | $21,000 | $36.80 a cell, crew of 3 | 35 cells | [Sierra No. 3, 1891](https://en.wikipedia.org/wiki/Sierra_No._3) |
| GWR steam railmotor | regional | 1903 | farming supply level 18 | steam | 55 km/h | 2.5 s | 1 | $8,000 | $27.40 a cell, crew of 2 | 25 cells | [GWR steam rail motors, 1903](https://en.wikipedia.org/wiki/GWR_steam_rail_motors) |
| Pacific Electric Red Car | regional | 1902 | basic goods supply level 19 | electric | 65 km/h | 1.5 s | 1 | $13,000 | $10.00 a cell, crew of 2 | - | [Pacific Electric Red Car, 1902](https://en.wikipedia.org/wiki/Pacific_Electric) |
| GCR Class 8B | express | 1903 | passengers supply level 19 | steam | 140 km/h | 10 s | 5 + dining car | $66,000 | $40.20 a cell, crew of 6 | 50 cells | [GCR Class 8B, 1903](https://en.wikipedia.org/wiki/GCR_Class_8B) |
| LB&SCR E2 | light | 1913 | farming supply level 20 | steam | 55 km/h | 3 s | 3 | $14,000 | $33.00 a cell, crew of 2 | 25 cells | [LB&SCR E2 class, 1913](https://en.wikipedia.org/wiki/LB%26SCR_E2_class) |
| GWR 4300 | general | 1911 | coal supply level 20 | steam | 100 km/h | 9.5 s | 5 | $30,000 | $48.00 a cell, crew of 3 | 42 cells | [GWR 4300 Class, 1911](https://en.wikipedia.org/wiki/GWR_4300_Class) |
| B&O Old Maud | heavy freight | 1904 | coal supply level 20 | steam | 50 km/h | 40 s | 6 | $39,000 | $110.00 a cell, crew of 5 | 50 cells | [Mallet locomotive (B&O No. 2400, 1904)](https://en.wikipedia.org/wiki/Mallet_locomotive) |
| LNER Flying Scotsman | general | 1923 | coal supply level 21 | steam | 130 km/h | 9 s | 5 | $42,000 | $64.00 a cell, crew of 3 | 50 cells | [LNER Flying Scotsman, 1923](https://en.wikipedia.org/wiki/LNER_Class_A3_4472_Flying_Scotsman) |
| SBB Ae 3/6 II | general | 1921 | copper and rubber supply level 21 | electric | 100 km/h | 6 s | 5 | $50,000 | $10.00 a cell, crew of 3 | - | [SBB Ae 3/6 II, 1921](https://en.wikipedia.org/wiki/SBB_Ae_3/6_series) |
| GWR 5700 Pannier | light | 1929 | farming supply level 22 | steam | 65 km/h | 3 s | 3 | $18,000 | $34.50 a cell, crew of 2 | 30 cells | [GWR 5700 Class, 1929](https://en.wikipedia.org/wiki/GWR_5700_Class) |
| GWR AEC railcar | regional | 1940 | farming supply level 23 | diesel | 120 km/h | 2 s | 1 | $27,000 | $20.00 a cell, crew of 2 | 60 cells | [GWR railcar No. 22, 1940](https://en.wikipedia.org/wiki/GWR_railcars) |
| Berlin S-Bahn ET 167 | regional | 1938 | basic goods supply level 23 | electric | 80 km/h | 1.5 s | 2 | $29,000 | $10.00 a cell, crew of 2 | - | [DRG Class ET 167, 1938](https://en.wikipedia.org/wiki/DRG_Class_ET_167) |
| PRR P5a Modified | general | 1935 | copper and rubber supply level 23 | electric | 145 km/h | 5 s | 5 | $69,000 | $10.00 a cell, crew of 3 | - | [Pennsylvania Railroad class P5, 1935](https://en.wikipedia.org/wiki/Pennsylvania_Railroad_class_P5) |
| PKP Ty2 | heavy freight | 1942 | coal supply level 23 | steam | 80 km/h | 38 s | 6 | $77,000 | $76.00 a cell, crew of 5 | 55 cells | [PKP class Ty2 (DRB Class 52), 1942](https://en.wikipedia.org/wiki/DRB_Class_52) |
| LNER A4 | express | 1935 | passengers supply level 23 | steam | 160 km/h | 8 s | 6 + dining car | $160,000 | $62.00 a cell, crew of 6 | 60 cells | [LNER Class A4, 1935](https://en.wikipedia.org/wiki/LNER_Class_A4) |
| GE 44-tonner | light | 1940 | farming supply level 24 | diesel | 56 km/h | 2 s | 2 | $20,000 | $22.50 a cell, crew of 2 | 60 cells | [GE 44-ton switcher, 1940](https://en.wikipedia.org/wiki/GE_44-ton_switcher) |
| SNCF 141 R | general | 1945 | coal supply level 24 | steam | 100 km/h | 8 s | 6 | $60,000 | $100.00 a cell, crew of 3 | 60 cells | [SNCF Class 141R, 1945](https://en.wikipedia.org/wiki/SNCF_Class_141R) |
| Union Pacific Big Boy | heavy freight | 1941 | coal supply level 24 | steam | 110 km/h | 35 s | 7 | $114,000 | $180.00 a cell, crew of 5 | 60 cells | [Union Pacific Big Boy, 1941](https://en.wikipedia.org/wiki/Union_Pacific_Big_Boy) |
| PRR GG1 | express | 1935 | passengers supply level 24 | electric | 160 km/h | 5 s | 6 + dining car | $167,000 | $12.30 a cell, crew of 6 | - | [Pennsylvania Railroad class GG1, 1935](https://en.wikipedia.org/wiki/Pennsylvania_Railroad_class_GG1) |
| BR Class 08 | light | 1952 | farming supply level 25 | diesel | 32 km/h | 2 s | 3 | $21,000 | $30.00 a cell, crew of 2 | 90 cells | [British Rail Class 08, 1952](https://en.wikipedia.org/wiki/British_Rail_Class_08) |
| Uerdingen Railbus VT 98 | regional | 1955 | farming supply level 25 | diesel | 90 km/h | 2 s | 2 | $34,000 | $24.00 a cell, crew of 2 | 70 cells | [Uerdingen railbus, 1955](https://en.wikipedia.org/wiki/Uerdingen_railbus) |
| EMD F7 | general | 1949 | oil and fuel supply level 25 | diesel | 120 km/h | 7 s | 6 | $79,000 | $44.00 a cell, crew of 3 | 100 cells | [EMD F7, 1949](https://en.wikipedia.org/wiki/EMD_F7) |
| EMD SD24 | heavy freight | 1958 | oil and fuel supply level 25 | diesel | 105 km/h | 30 s | 5 | $195,000 | $66.00 a cell, crew of 5 | 100 cells | [EMD SD24, 1958](https://en.wikipedia.org/wiki/EMD_SD24) |
| EMD E8 | express | 1949 | passengers supply level 25 | diesel | 150 km/h | 7 s | 6 + dining car | $155,000 | $48.00 a cell, crew of 6 | 100 cells | [EMD E8, 1949](https://en.wikipedia.org/wiki/EMD_E8) |
| PKP SM42 | light | 1963 | farming supply level 26 | diesel | 90 km/h | 2 s | 3 | $54,000 | $27.00 a cell, crew of 2 | 90 cells | [PKP class SM42 (Fablok 6D), 1963](https://en.wikipedia.org/wiki/PKP_class_SM42) |
| Budd RDC | regional | 1949 | farming supply level 26 | diesel | 137 km/h | 2 s | 2 | $48,000 | $24.00 a cell, crew of 2 | 80 cells | [Budd Rail Diesel Car, 1949](https://en.wikipedia.org/wiki/Budd_Rail_Diesel_Car) |
| PKP EN57 | regional | 1961 | basic goods supply level 26 | electric | 110 km/h | 1.2 s | 3 | $69,000 | $10.00 a cell, crew of 2 | - | [PKP class EN57, 1961](https://en.wikipedia.org/wiki/PKP_class_EN57) |
| PKP EU07 | general | 1965 | copper and rubber supply level 26 | electric | 125 km/h | 5 s | 7 | $119,000 | $11.20 a cell, crew of 3 | - | [PKP class EU07, 1965](https://en.wikipedia.org/wiki/PKP_class_EU07) |
| Union Pacific GTEL | heavy freight | 1958 | oil and fuel supply level 26 | gas turbine | 105 km/h | 30 s | 12 | $282,000 | $240.00 a cell, crew of 5 | 120 cells | [Union Pacific GTELs, 1958](https://en.wikipedia.org/wiki/Union_Pacific_GTELs) |
| JNR DE10 | light | 1966 | farming supply level 27 | diesel | 85 km/h | 2 s | 3 | $57,000 | $36.00 a cell, crew of 2 | 100 cells | [JNR Class DE10, 1966](https://en.wikipedia.org/wiki/JNR_Class_DE10) |
| PKP SU46 | general | 1974 | oil and fuel supply level 27 | diesel | 120 km/h | 6 s | 7 | $131,000 | $56.00 a cell, crew of 3 | 120 cells | [PKP class SU46, 1974](https://en.wikipedia.org/wiki/PKP_class_SU46) |
| GE E60 | general | 1972 | copper and rubber supply level 27 | electric | 145 km/h | 5 s | 7 | $167,000 | $24.50 a cell, crew of 3 | - | [GE E60, 1972](https://en.wikipedia.org/wiki/GE_E60) |
| PKP ET22 | heavy freight | 1969 | copper and rubber supply level 27 | electric | 125 km/h | 8 s | 5 | $215,000 | $24.60 a cell, crew of 5 | - | [PKP class ET22, 1969](https://en.wikipedia.org/wiki/PKP_class_ET22) |
| Union Pacific Centennial | heavy freight | 1969 | oil and fuel supply level 27 | diesel | 145 km/h | 28 s | 7 | $318,000 | $116.00 a cell, crew of 5 | 150 cells | [EMD DDA40X Centennial, 1969](https://en.wikipedia.org/wiki/EMD_DDA40X) |
| Shinkansen 0 Series | express | 1964 | passengers supply level 27 | electric | 210 km/h | 7 s | 7 + dining car | $330,000 | $30.30 a cell, crew of 6 | - | [0 Series Shinkansen, 1964](https://en.wikipedia.org/wiki/0_Series_Shinkansen) |
| EMD MP15 | light | 1974 | farming supply level 28 | diesel | 105 km/h | 2 s | 4 | $75,000 | $36.00 a cell, crew of 2 | 120 cells | [EMD MP15DC, 1974](https://en.wikipedia.org/wiki/EMD_MP15DC) |
| JNR KiHa 40 | regional | 1977 | farming supply level 28 | diesel | 95 km/h | 2 s | 3 | $63,000 | $32.00 a cell, crew of 2 | 100 cells | [JNR KiHa 40, 1977](https://en.wikipedia.org/wiki/KiHa_40) |
| DB Class 103 | general | 1970 | copper and rubber supply level 28 | electric | 200 km/h | 4.5 s | 7 | $212,000 | $20.30 a cell, crew of 3 | - | [DB Class 103, 1970](https://en.wikipedia.org/wiki/DB_Class_103) |
| BR InterCity 125 | express | 1976 | passengers supply level 28 | diesel | 200 km/h | 5 s | 7 + dining car | $314,000 | $66.00 a cell, crew of 6 | 140 cells | [InterCity 125, 1976](https://en.wikipedia.org/wiki/InterCity_125) |
| Dongfeng DF7 | light | 1982 | farming supply level 29 | diesel | 100 km/h | 2 s | 4 | $72,000 | $52.50 a cell, crew of 2 | 120 cells | [China Railways DF7, 1982](https://en.wikipedia.org/wiki/List_of_locomotives_in_China) |
| DB Class 101 | general | 1996 | copper and rubber supply level 29 | electric | 220 km/h | 4 s | 8 | $275,000 | $17.80 a cell, crew of 3 | - | [DB Class 101, 1996](https://en.wikipedia.org/wiki/DB_Class_101) |
| SNCF TGV Sud-Est | express | 1981 | passengers supply level 29 | electric | 270 km/h | 6 s | 8 + dining car | $468,000 | $38.70 a cell, crew of 6 | - | [SNCF TGV Sud-Est, 1981](https://en.wikipedia.org/wiki/SNCF_TGV_Sud-Est) |
| GE AC6000CW | heavy freight | 1995 | oil and fuel supply level 30 | diesel | 120 km/h | 25 s | 9 | $375,000 | $130.00 a cell, crew of 5 | 160 cells | [GE AC6000CW, 1995](https://en.wikipedia.org/wiki/GE_AC6000CW) |
| Alstom Coradia LINT | regional | 1999 | farming supply level 31 | diesel | 120 km/h | 1.5 s | 3 | $77,000 | $32.00 a cell, crew of 2 | 120 cells | [Alstom Coradia LINT, 1999](https://en.wikipedia.org/wiki/Alstom_Coradia_LINT) |
| Stadler FLIRT | regional | 2004 | basic goods supply level 31 | electric | 160 km/h | 1 s | 3 | $98,000 | $10.00 a cell, crew of 2 | - | [Stadler FLIRT, 2004](https://en.wikipedia.org/wiki/Stadler_FLIRT) |
| Siemens Eurorunner | general | 2002 | oil and fuel supply level 31 | diesel | 140 km/h | 5 s | 8 | $254,000 | $58.00 a cell, crew of 3 | 160 cells | [Siemens Eurorunner, 2002](https://en.wikipedia.org/wiki/Eurorunner) |
| LKAB IORE | heavy freight | 2000 | copper and rubber supply level 31 | electric | 80 km/h | 15 s | 15 | $406,000 | $143.40 a cell, crew of 5 | - | [LKAB IORE, 2000](https://en.wikipedia.org/wiki/Iore) |
| Transrapid Shanghai | express | 2004 | passengers supply level 31 | maglev | 431 km/h | 5 s | 10 + dining car | $2,500,000 | $24.00 a cell, crew of 6 | - | [Transrapid, 2004](https://en.wikipedia.org/wiki/Transrapid) |
| Newag 6Dg | light | 2010 | farming supply level 32 | diesel | 90 km/h | 1.5 s | 4 | $80,000 | $30.00 a cell, crew of 2 | 150 cells | [Newag 6Dg, 2010](https://en.wikipedia.org/wiki/Newag_6Dg) |
| Newag Impuls | regional | 2012 | basic goods supply level 32 | electric | 160 km/h | 1.2 s | 3 | $100,000 | $10.00 a cell, crew of 2 | - | [Newag Impuls, 2012](https://en.wikipedia.org/wiki/Newag_Impuls) |
| PKP EU44 Husarz | general | 2008 | copper and rubber supply level 32 | electric | 230 km/h | 3 s | 8 | $354,000 | $14.00 a cell, crew of 3 | - | [Siemens EuroSprinter (PKP EU44), 2008](https://en.wikipedia.org/wiki/EuroSprinter) |
| Shinkansen N700 | express | 2007 | passengers supply level 32 | electric | 300 km/h | 4 s | 9 + dining car | $574,000 | $47.30 a cell, crew of 6 | - | [N700 Series Shinkansen, 2007](https://en.wikipedia.org/wiki/N700_Series_Shinkansen) |
| EMD SD70ACe-T4 | heavy freight | 2016 | oil and fuel supply level 33 | diesel | 113 km/h | 22 s | 10 | $412,000 | $104.00 a cell, crew of 5 | 200 cells | [EMD SD70ACe-T4, 2016](https://en.wikipedia.org/wiki/EMD_SD70_series) |
| Shenhua 24 | heavy freight | 2020 | copper and rubber supply level 33 | electric | 120 km/h | 12 s | 14 | $575,000 | $104.00 a cell, crew of 5 | - | [Shen 24, 2020](https://en.wikipedia.org/wiki/List_of_most_powerful_locomotives) |
<!-- end table -->

What each engine was and what it was known for, as the Buy screen tells it under its figures and the
help beside them (`railroads.ui.engine_guide`, with what each kind of engine and each fuel is for):

<!-- table: engine stories -->

**Pioneer**

- **Penydarren steam wagon**, 1804: Richard Trevithick's engine pulled the first train ever moved by steam on rails, at the Penydarren ironworks in Wales on 21 February 1804. It drew ten tons of iron and 70 men, but it was so heavy that it broke the brittle cast iron rails.
- **Catch Me Who Can**, 1808: Trevithick's last railway engine ran round a circle of track in London in 1808, and anyone who paid could ride behind it: the first passengers to buy a ride on a steam train. The rails broke under it, and the show soon closed.
- **Salamanca**, 1812: The first steam engine to pay its way, built by Matthew Murray for the Middleton coal railway in Leeds. It pulls itself along by a cogwheel on a toothed rail, as few then trusted smooth wheels to grip, and it was the first with two cylinders.
- **Puffing Billy**, 1813: Built for the Wylam colliery near Newcastle, it took coal down to the river for almost 50 years and showed that smooth wheels grip smooth rails. It is the oldest steam locomotive still in existence.
- **Locomotion**, 1825: George and Robert Stephenson's engine pulled the opening train of the Stockton and Darlington in 1825, the first steam train to carry passengers on a public railway. Rods join its wheels, so that they slip less.
- **Rocket**, 1829: It won the Rainhill Trials of 1829, held to choose the engines of the Liverpool and Manchester Railway. Its boiler full of small tubes made far more steam than any before, and nearly every steam engine after it was built that way.
- **Lion**, 1838: Built in Leeds for the goods trains of the Liverpool and Manchester Railway. When its days on the line were over it pumped water at the Liverpool docks until the 1920s, and in 1953 it starred in the film The Titfield Thunderbolt.

**Light**

- **Novelty**, 1829: The crowd's favourite at the Rainhill Trials of 1829: light, pretty and the fastest there, until it broke down and left the prize to the Rocket. It carries its own water and coke, so it counts as the first tank engine.
- **Adler**, 1835: Built by the Stephensons in Newcastle, it opened Germany's first steam railway in 1835, from Nuremberg to Fürth, and took nine minutes over it. It pulled up to nine carriages with 192 people, but coal was so dear there that horses still drew most of the trains.
- **Furness Coppernob**, 1846: Named after the great copper dome over its firebox, it hauled iron ore and slate on the Furness Railway for over 50 years. Splinters of a bomb that fell on Barrow station in 1941 left holes in the copper that are still there.
- **Metropolitan A Class**, 1864: It worked the first underground railway in the world, in London. In the tunnels it turned its used steam back into water in the side tanks instead of blowing it up the chimney, to keep the air a little clearer.
- **Prussian T 3**, 1882: A small, simple tank engine for German branch lines and yards. More than 1,500 were built from 1882 on, and many went on to work for factories: the last was withdrawn in Poland in 1988.
- **LB&SCR E2**, 1913: Ten were built in Brighton from 1913 to move goods wagons and empty carriages about. They were strong for their size but carried little water, so they kept to short trips.
- **GWR 5700 Pannier**, 1929: The Great Western's maid of all work: 863 were built from 1929 to 1950 for yards, branch lines and local passenger trains. Its water hangs in two flat tanks either side of the boiler, like a donkey's panniers.
- **GE 44-tonner**, 1940: It weighs 44 tons for a reason: from 45 tons on, American railroads had to put a second man in the cab. With one driver and no fire to look after it was cheap to keep, just right for small yards and short lines.
- **BR Class 08**, 1952: Britain's standard yard engine: almost a thousand were built from 1952, and around a hundred still work today. It is slow but very strong for its size, made to start heavy trains and stop them again all day long.
- **PKP SM42**, 1963: Poland's best known yard engine, built by Fablok in Chrzanów for 30 years from 1963. Railwaymen call it Stonka, the potato beetle. It sorts wagons, runs short goods trains and is still met all over the country.
- **JNR DE10**, 1966: Japan's diesel for yards and branch lines: 708 were built from 1966. Five axles spread its weight over light track, and it passes its power to the wheels through oil instead of electric motors.
- **EMD MP15**, 1974: Its name says what it is: MP for multi purpose, 15 for 1,500 horsepower. General Motors built it to sort wagons in American yards and then take them down the line itself, steadily enough for the open road.
- **Dongfeng DF7**, 1982: A six-axle diesel from Beijing, built from 1982 for the big Chinese yards and for heavy trains between them. Dongfeng, the name of China's diesels, means the east wind.
- **Newag 6Dg**, 2010: An old SM42 made new by Newag in Nowy Sącz: the frame stayed, the rest is modern. A cleaner engine, a low nose to see over and a computer in charge, and the driver can even run it by remote control from the ground.

**Regional**

- **GWR steam railmotor**, 1903: A small steam engine and a carriage in one body. It could be driven from either end, so it needed no turning at the end of a branch, and it stopped at tiny halts to win back the people the new trams had taken.
- **Pacific Electric Red Car**, 1902: Red cars like this ran all over Los Angeles on the Pacific Electric, in the 1920s the largest electric railway in the world. The line to Long Beach opened in 1902, and whole towns grew up along the tracks.
- **GWR AEC railcar**, 1940: The Great Western's streamlined diesel railcars were nicknamed Flying Bananas. They served quiet lines a steam train was too dear for, with engines much like those of London's buses. This is No. 22, built in 1940.
- **Berlin S-Bahn ET 167**, 1938: A two-car electric train of the Berlin S-Bahn, built from 1938 and quick away from its many stops. These trains outlived the war and the divided city: the last were retired in 2003.
- **Uerdingen Railbus VT 98**, 1955: The red railbus that kept the branch lines of West Germany open. It is light as a bus and cheap to run, so it paid where steam trains no longer did. With its sister types, some 3,300 cars were built.
- **Budd RDC**, 1949: A railcar of stainless steel with its diesels under the floor. It let North American railroads keep running lines too quiet for a whole train, and several coupled together are driven from the front one. 398 were built.
- **PKP EN57**, 1961: The train every Pole has ridden. Pafawag in Wrocław built over 1,400 of these three-car electric sets in more than 30 years, for city suburbs and long trips alike, and rebuilt ones still run.
- **JNR KiHa 40**, 1977: The diesel railcar of the Japanese countryside, 888 of them built from 1977. It is heavy and sturdy enough for the snows of the north, and it ran for over 40 years on lines with only a few passengers a day.
- **Alstom Coradia LINT**, 1999: A light diesel for country lines, built in Germany, with low floors to step straight in from the platform. Its name is short for the German for light innovative local railcar.
- **Stadler FLIRT**, 2004: A light, fast electric from Switzerland, quick away from every stop. FLIRT stands for Fast Light Innovative Regional Train, and railways in more than 20 countries have bought it, the Polish ones among them.
- **Newag Impuls**, 2012: Newag's electric train from Nowy Sącz, built from 2012 and now at work in most of Poland. On trial one ran at over 220 km/h, the fastest any Polish train has gone.

**General**

- **Stephenson Planet**, 1830: Robert Stephenson's next step after the Rocket: the cylinders moved to the front, under the smokebox, and the driving wheels to the back. It ran better and lasted longer, and engines were built to its plan for years.
- **The General**, 1855: The engine with eight wheels and a wood fire that opened up America. In 1862 Union raiders stole the General in Georgia, and its conductor chased them for 87 miles, at first on foot, until it ran out of wood and water.
- **Midland Railway 158A**, 1866: Matthew Kirtley's engine for the Midland's expresses, built at Derby in 1866, its wheels held in deep frames outside them. Rebuilt later, it worked on into the 1940s, and it is kept at Butterley in the Midland's crimson lake.
- **LB&SCR Gladstone**, 1882: William Stroudley's express engine for the line from London to Brighton, with its two big driving wheels in front and none ahead of them. No. 214 Gladstone was the first of 36, and in 1927 a society bought it to save it: it stands in York in Stroudley's ochre.
- **Sierra Railway No. 3**, 1891: Built in 1891 and bought by a short line in the hills of California, it became the most filmed locomotive in the world. High Noon and Back to the Future Part III are two of its films.
- **GWR 4300**, 1911: George Jackson Churchward's engine for any train on the Great Western, built from 1911: 342 of them, as at home with goods as with passengers. Some went to France in the war of 1914, painted in the army's khaki.
- **LNER Flying Scotsman**, 1923: Nigel Gresley's express engine for the line from London to Edinburgh, which it ran without a stop in 1928. In 1934 it became the first steam engine officially timed at 100 miles an hour.
- **SBB Ae 3/6 II**, 1921: Switzerland has rivers and no coal, so it put up wires early. This engine's motors were too big to fit between the wheels, so they stand up in its body and turn them through rods, like a steam engine's.
- **PRR P5a Modified**, 1935: The Pennsylvania Railroad's electric for any train. After a crash at a level crossing killed a driver, the last ones got a cab in the middle, safe behind a long nose: that is what Modified means.
- **SNCF 141 R**, 1945: France came out of the war short of engines, and factories in America and Canada built it 1,340 of these. Seventeen went down with their ship in a storm; the rest pulled everything, everywhere, until the end of French steam.
- **EMD F7**, 1949: The round-nosed diesel that took over from steam across America. General Motors sold it for freight, but it pulled famous passenger trains just as well, and thousands were built in less than five years.
- **PKP EU07**, 1965: The workhorse of Poland's electric lines, grown from a British design and built at home from 1965. It takes passenger trains and freight alike, and after 60 years it is still seen every day.
- **PKP SU46**, 1974: A Polish diesel from Cegielski in Poznań for the main lines without wires, at home with passengers and freight. Where older diesels carried a boiler for it, this one heats its coaches with electricity. Only 54 were built.
- **GE E60**, 1972: General Electric built it for a coal railway in Arizona and then for Amtrak, to take over from the GG1. It was very strong, but it ran badly at high speed and was never let go as fast as planned.
- **DB Class 103**, 1970: The flagship of West Germany's railways, red and cream and shaped for speed. From 1970 it led the best expresses at 200 km/h, and for 30 years no engine stood for fast trains the way it did.
- **DB Class 101**, 1996: It took over Germany's Intercity trains from the Class 103: 145 were built from 1996 to 1999. Its modern motors pull harder and need less care, and when it brakes it sends power back into the wires.
- **Siemens Eurorunner**, 2002: Siemens' diesel for the lines without wires. Austria bought the first hundred and calls it Hercules; Lithuania runs a longer one with six axles.
- **PKP EU44 Husarz**, 2008: A Siemens EuroSprinter bought to take Polish expresses to Berlin, where the wires carry another current. In Poland it is the Husarz, the winged hussar. In 2006 a sister engine reached 357 km/h, a world record for a locomotive.

**Heavy freight**

- **LNWR DX Goods**, 1858: John Ramsbottom's plain goods engine for the London and North Western. 943 were built, more than of any other steam engine in Britain, all from the same parts, so that mending them was quick.
- **V&T No. 13 Empire**, 1873: It worked the Virginia and Truckee in Nevada, the line that brought down the silver of the Comstock mines. It burns wood and shines with paint and brass, as engines did then, and stands today in a museum in Sacramento.
- **Lehigh Valley Consolidation**, 1866: The first engine of its kind, with eight driving wheels to take coal over the hills of Pennsylvania. It was named after the merger of two railways in 1866, and became the pattern for the freight engines of all America.
- **B&O Old Maud**, 1904: America's first Mallet: two engines under one long boiler, jointed so that they follow the curves. In 1904 nothing was stronger. It pushed trains over the mountains of the Baltimore and Ohio, and its crews named it after a stubborn mule in the comics.
- **PKP Ty2**, 1942: A German war engine, made simple so that it could be built fast: more than 6,000 were. After the war over a thousand stayed in Poland as the Ty2, and they hauled its freight into the 1980s.
- **Union Pacific Big Boy**, 1941: 25 of them were built to take freight over the mountains of Wyoming and Utah without a helper. Engine and tender are 40 metres long and weigh over 500 tonnes. One, No. 4014, has run again since 2019.
- **EMD SD24**, 1958: The first diesel from General Motors with a turbocharger as standard. The thin air of the mountains takes nothing from its 2,400 horsepower. This one wears the red of the Burlington.
- **Union Pacific GTEL**, 1958: A jet engine's cousin on rails: a gas turbine of 8,500 horsepower, burning oil too thick for a diesel. It was the strongest engine of its day, and so loud that it was called the Big Blow. When its fuel grew dear, it was gone.
- **PKP ET22**, 1969: Poland's great freight engine: nearly 1,200 were built in Wrocław from 1969 to 1989. Railwaymen call it Byk, the bull. Coal trains are its trade, but it has pulled passengers too.
- **Union Pacific Centennial**, 1969: The strongest diesel ever built on one frame: two engines, 6,600 horsepower and 30 metres long. It is named for the hundredth birthday, in 1969, of the first railway across America.
- **GE AC6000CW**, 1995: 6,000 horsepower from a single diesel, among the strongest there are. In Australia in 2001 eight of them moved the longest and heaviest train ever run: 7.3 km of iron ore wagons weighing almost 100,000 tonnes.
- **LKAB IORE**, 2000: Two halves that work as one. They bring iron ore from Kiruna in the far north of Sweden to the port of Narvik, 68 wagons and 8,600 tonnes at a time. Running loaded downhill, they make power as they brake.
- **EMD SD70ACe-T4**, 2016: General Motors' old locomotive works built it to meet America's strictest rules on exhaust. For that it got a new kind of engine, after more than 70 years of building on the one before.
- **Shenhua 24**, 2020: Six sections and 24 axles, built in China in 2020: the most powerful electric locomotive in the world. It takes coal trains of 10,000 tonnes through the hills on its own.

**Express**

- **GNR Stirling Single**, 1870: One pair of driving wheels over two metres tall sends Patrick Stirling's engine down the line from London to York. Its kind ran in the races to the north of 1888 and 1895, when railways fought over the fastest train to Scotland.
- **GCR Class 8B**, 1903: John Robinson's express engine for the Great Central, and one of the most handsome of its day. Its crews called it the Jersey Lily, after the actress Lillie Langtry.
- **LNER A4**, 1935: Nigel Gresley's streamlined engine for the fast trains from London to the north. In 1938 one of the class, Mallard, reached 126 miles an hour, and no steam engine has ever been faster.
- **PRR GG1**, 1935: The Pennsylvania Railroad's electric for the line from New York to Washington, in a smooth welded shell that Raymond Loewy had a hand in. 139 were built, and they worked for almost 50 years.
- **EMD E8**, 1949: General Motors' passenger diesel, with two engines behind its long nose, so that one could bring the train home. It led the silver streamliners of the 1950s; this one wears the red and silver of the Santa Fe.
- **Shinkansen 0 Series**, 1964: The first bullet train. It opened the new line from Tokyo to Osaka in October 1964, days before the Olympics, and cut the trip from more than six hours to four. No train before it ran so fast every day.
- **BR InterCity 125**, 1976: A power car at each end and coaches between, and no wires needed. Britain built it to tide it over until something better came; it ran for over 40 years and set the record for diesels, nearly 240 km/h.
- **SNCF TGV Sud-Est**, 1981: France's first high speed train, from Paris to Lyon in 1981. Neighbouring coaches share a bogie, which keeps it steady. Before it carried a passenger, one ran at 380 km/h, a world record.
- **Transrapid Shanghai**, 2004: Magnets hold it about a centimetre off its guideway and pull it along, with no wheel touching anything. Its one line in daily service links Shanghai with its airport, 30 km in under eight minutes.
- **Shinkansen N700**, 2007: It leans a little into the curves, so it hardly slows for them, and gets up to speed faster than any bullet train before it. Now and then a pink 500 Series comes in its place.

<!-- end table -->

Electric engines run only on electrified track, and the maglev only on a maglev guideway, which can
be laid once it is on sale. The Wires lens above the minimap lights track with overhead wires up in
yellow and puts a red sign wherever the wires stop while plain track goes on. A train's engine is chosen when it is bought. It can be upgraded later from the
Trains window to any newer engine of its line on sale, keeping its name, stops and cars, for the new
engine's price less half the old one's, which is what selling it would give. The same menu upgrades
every train of that line with an older engine at once, and no other, as many as the cash allows,
in the order they were bought.
Every train sets off from a stand, from a stop or after letting another train by, and picks up
speed evenly until it runs at full speed after its engine's time to full speed, in seconds of play
at normal speed.

### Churches

Churches never die out: one with no wax waits for it, however long it takes. Churches go up in towns (15 population points in the neighbourhood) where no other church of
any rank stands within 4 hexes. They do not merge but rise with the town: a church becomes a
basilica in a city (35), and a basilica a cathedral in a big city (65). The first cathedral in a
metropolis (100) becomes the map's one St. Peter's Basilica. St. Peter's works miracles (`MIRACLES`): whatever
it gets, every month it hands out 213,769 faith and 100 wine made of water, and feeds the crowds
3,000 bread and 2,000 fish from the 5 loaves and 2 fish it takes, and it is always satisfied. Each point of worship sends and wants 0.6 passengers
(church 5, basilica 20, cathedral 50, St. Peter's Basilica 2137), and half as much mail like any
other building. Honey counts as food; wax comes only from beekeepers and incense only from groves
in hot deserts. Churches burn wax to make faith; homes take a little as a bonus until electric
light in 1882, and theatres, the royal palace and hospitals always do, while furniture makers and
shoe works make up to a quarter more with it.

### Finding things

The magnifier above the minimap (or F) opens a list of every kind of building; type part of a
name, or a good it makes or wants. Picking one outlines every one on the map and marks them on the
overview, and the arrow buttons or the left and right keys step from one to the next, nearest the
view first. Help in the top bar (or H) lists every building with what it makes
and wants in a month, every good with its market price, its freight and who makes and wants it, and every
engine with the engine table above, its Wikipedia links clickable.

### Reports

Reports in the top bar (or G) opens the reports. At the top, a line shows the
company's worth at the start of every month against its target, drawn on to 1 January 2050. Under
it, Monthly, Quarterly
and Yearly pick how the money is shown: a table of what it went in and out on in the last period and
the one under way, and a chart of every period's profit, brass above nothing and red below. The next
chart shows the cars
delivered each year as stacked bars, one colour per good. A car counts as delivered when it leaves
its load at a station other than the one it was loaded at. The other charts show the stations you
had at the end of each year since play began and the population of the whole map. The population chart goes back to
the year history starts, 850. The year under way shows as it stands so far. The charts can be
zoomed and dragged, and double-clicking one fits it again (railroads.sim.stats,
railroads.ui.reports_window).

The Goods tab lists what each good earned in each of the last five years, the most first, and its
share of all of it: the freight of what the stations handed out, the fares of passengers and mail,
and what the player's own buildings sold to the stations (`Finances.by_good`).

### Building and trains

Each station takes the name of the real town it stands in (`railroads.places`): of the places
whose reach covers it, the one it is deepest within, where a village of 500 reaches about a
kilometre from its centre and a city of a million about 13. Outside every town it takes the
closest place within 50 km. A second station with the same name is numbered ("Łódź [2]"), and a
station with no place that near is called Station 1, Station 2 and so on. Zoomed in, each
station's name shows on a tag above it.

A game starts with $100,000 on Normal, $150,000 on Easy and $80,000 on Hard
(`railroads.sim.company.START_CASHES`). Track costs $1,000 a cell on the flat, $1,500
in hills, twice that across a minor river, $25,000 a cell of wooden bridge, $50,000 stone, $75,000 steel and $125,000 concrete and $70,000 a cell of tunnel;
double track 3 times as much as single and quadruple track, from era 3, 5 times; wires, only once
an electric engine is on sale, cost $500 a cell more over single track and grow as the track does, so a cell on the
flat costs $3,000 double, $5,000 quadruple, $1,500 electric, $4,500 double and electric and $7,500
quadruple and electric; a maglev guideway $100,000 a cell for each beam, one over single track
and two over double, never quadruple, with no wires. Quadruple track is two
tracks each way: express engines and regional units take the inner, fast track first and other trains
the outer, slow one, so two trains going the same way run side by side and a fast one passes a
slow one. A station on quadruple track has four tracks through it round two island platforms, the
two tracks each way either side of one, the outer tracks opening out to make room. A station costs $15,000 and the Planet $11,000, which
sells back for half. Stations rise through five levels, for $50,000, $250,000, $1,500,000 and
$10,000,000: a new one hands goods out a cell around it, and each level a cell further, gathers
them a cell further and adds 5 cars' worth of room for every good. A station reaches no further
than at level 3: at level 4 it gets a second platform instead and at level 5 a third, raising it
there asks where the new one goes, in a free cell up to 2 cells from the station, with its own way
through that Q or the mouse wheel turns, for what clearing the cell costs, and the station window
offers it again until it is built. Track is laid to a platform as to any station, and as long as
no track joins either of its ends it turns to take track laid into its side. The station serves trains at all
its platforms as one, with one stockpile, handing goods out and gathering them as far round each
platform as round itself; trains cross between platforms beside each other inside the station,
and as they set off for it, and again over the last few blocks of their way, take whichever
platform they reach quickest, counting the way on to the stop after and every cell of track other
trains hold on either way as four cells more, and set off again from there. An engine shed, a
roundhouse with a water tower and a coal stage put up up to 2 cells from a station from level 3, takes the place of any track in its cell with its own, which Q
or the mouse wheel turns as it is placed and which track is laid to as to a station: a train
waiting at the station with cars locked to fill that the station holds too little for goes into the
shed and waits there in a stall of the roundhouse, its engine drawn small with its front out of
the stall's door, leaving the platforms to other trains, and comes back to load once the station
holds enough, coming out of the shed onto its lead. A shed holds 3 trains, and 6 and 9 once raised for $200,000 and $800,000;
with it full, or without a shed, a train waits at its platform. Trains go into a shed and out of
it again, never through it. Platforms go with
their station when it is bulldozed or moved. A station hands goods out and gathers them around
every platform as well as its own cell. Level 4 is drawn as a junction station between two clock
towers under a long glass shed, level 5 as a central station with a tall clock tower and three
sheds, and an added platform as a stone island under a long canopy. A station costs $15,000 to build and
$50,000, $250,000, $1,500,000 and $10,000,000 to raise to levels 2 to 5, with its storage upgrades
at the prices of 1850, a fifth more with every era after (`era_price`). Every year it costs 2% of
what its level costs this era to keep: building it at level 1, the last raise above that, so $300
a year at level 1 and $5,000 at level 3 in 1850. Every month each cell of track costs $2,
twice as much where it is double and 4 times where it is quadruple, $50 more for each track where
it is electric and $600 more for each beam of a maglev guideway, charged once a cell for
the dearest track in it (`track_upkeep`). Building needs the cash for it, but upkeep is charged
anyway and can run into debt, which bankrupts the company after six months (see The goal). The top bar shows the cash over what last month left, with this month's and last month's books on hover, the Reports window the last and this month's, quarter's or year's books by what the money went on, and the
build bar shows what the track under the mouse would cost. Route planning still weighs hills,
bridges and tunnels lightly, so it stays quick; click a point in between to steer track round a
river.

Every good has a market price, five times the figure in the table below. Freight earns a fifth of
it, the figure in the table, for each unit buildings take out of a station: what trains brought
there and what the station gathered itself alike, one price however short the building was
(`railroads.sim.railway`). Buildings take only what they are short of; the rest waits in the
station. Each station keeps its demand (`railroads.sim.demand`): every month what the buildings in
its inner area were left short of after the goods buildings around hand out on their own, and the
passengers and mail the buildings around send; what they take, and the passengers and mail getting
off, use it up until the month turns. Passengers and mail pay their figure while that demand
lasts and nothing past it. The station window shows, need by need, how much of it was met this
month and last, and good by good what the station holds now and what came last month, as the stops
of a schedule do for the goods to load there and for what the next stop wants. Each station also
counts, month by month over the last three, what trains unloaded there and took on and what the
buildings around took of it, at once or later (`railroads.sim.station_goods.Moved`): the window's
Advanced tab draws each good's way through the station from these, from the buildings that make it
to those that take it, with last month's amounts over the arrows and the average under them.

The figures in the table are a good's base; what a unit earns follows a price list
(`railroads.sim.tiles`): its tile's demand over its supply, to the power of 0.8, both as many
times their base as the levels give, and that over the supply, half as much for every doubling
of what the tile makes. Prices change only when a tile goes up, on
1 January, and the supply and demand screen shows what each pick would do to them before it is
made. So prices start high, about 1.6 times their base in 1804 when little is made, and they fall
to about a fifth over the game: in 2050 every tile but coal earns about 0.2 of its base, and
coal, winding down, about 0.75. The player's own
buildings sell to their stations at that price too. The Reports window's Prices tab charts every
tile's price over the years and lists the boards now. All of that is on Normal: Easy marks every
price up 1.25 times and Hard down to 0.75 for the whole game (`Tiles.markup`), and the supply and
demand screen, the Reports window and what buildings' shares cost show the marked prices.

<!-- table: freight -->
| Freight a unit | Goods |
|---|---|
| $10 or less | wheat 7, bread 10, maize 10, rice 10 |
| $11-20 | clay 13, coal 13, limestone 13, sand 13, logs 19 |
| $21-40 | chickens 22, coffee 22, iron ore 22, planks 22, potatoes 22, refined sugar 22, salt 22, soybeans 22, fertiliser 23, gas 23, wood chips 27, apples 35, bananas 35, cans 35, cocoa 35, eggs 35, milk 35, miso 35, oranges 35, tofu 35, oil 36, sugar 36, tea 36 |
| $41-200 | fuel 41, fish 47, meat 47, rubber 50, cotton 57, plastics 57, barrels 59, beer 59, clothes 59, dairy products 59, dates 59, grapes 59, juice 59, newspapers 59, sake 59, sheep 59, soy sauce 59, vodka 59, wool 59, flax 76, hops 76, cola 90, dried fish 90, incense 90, leather 90, sausages 90, shoes 90, chemicals 94, guns 94, glass 95, honey 95, pigs 95, pots 95, goods 110, paper 122, wine 129, copper 134, tools 138, furs 146, porcelain 146, silk 146, stove tiles 146, wax 146, bricks 153, cement 156 |
| over $200 | electronics 280, castings 340, silver 340, furniture 380, steel 400, appliances 440, cattle 480, machinery 940, gold 1,200, luxury goods 1,200, diamonds 2,500, cars 8,200, tanks 2e+04, planes 3.043e+06 |
<!-- end table -->

Cattle's freight counts that they pay twice the usual, as live animals are hard to haul
(`TRANSIT_PAY`). Passengers pay $20 and mail $53, as they get off the train. A good is worth
nothing where no building wants it.

Stations also send and want passengers and mail. Every month each building in a station's inner
ring sends passengers by its points, the same number it wants to receive: 0.6 per population or worship point,
0.3 per food or timber point, 1 per ore, oil or industry point, 2 per military point, 3 per corporate
point, 4 per entertainment point, 5 per trade point and 120 per air point, so that most of a town's
passengers come from its homes, shops and venues rather than from the fields round it. Half as many pieces of mail go with them, rounded down for the station as a whole. As many
coaches of passengers and vans of mail as it holds cars of each good wait at a station, and only
for a month: those no train took are gone when the next month's come. They ride
in passenger coaches of 34 and mail vans of 21 and earn money where they get off just like cargo,
by the demand there, which only trains use up; they then go on their way rather than waiting to
be handed out. That demand lasts three months (`railroads.sim.demand`): what was left of it in
the two months before is added to the month's own, those getting off use up the oldest first, and
what is three months old is gone.

Buildings that send passengers make towns (railroads.sim.towns), all but what grows on the land or is
dug from it: fields, orchards, herds, woods, fisheries, mines and wells. Whenever one goes up, its
cell and every cell next to it with such a building take the town sending the most passengers among
them, or a new town if none of them has one, so a lone house starts its own. Any other town with a
cell there joins the winner whole, so towns that grow into each other always merge. A cell with only
fields, mines and the like belongs to a town right beside it, further off to none, and never joins
two towns; a station among them alone has no town, and its passengers and mail travel anywhere. A
cell that empties leaves its town. A station belongs to the town sending the most passengers from its inner
ring, worked out when it is built and again every year, and its window shows the town's colour and
any other station of yours in it. Passengers and mail never board for a stop in the station's own
town, so two stations in one town can't carry them to each other for pay; a train waiting for a
full load doesn't wait for them. The Towns lens above the minimap tints every town's land its own
colour.

The build bar along the bottom of the map chooses what a left click builds (keys 1 and 2): a station (what stands in the cell moves aside; built on a line, it takes the line's way and
the place of its track; elsewhere it turns towards track ending next to it, or runs across; Q or
the mouse wheel turns it while it is being placed, and its track shows greyed out through the
cell, over the reach of an open station too), track, or
the bulldozer (key 3). Clearing costs
money (`railroads.sim.demolition`). Every building that has to leave a cell for a station,
platform, facility or track, smallest first, is moved aside (`railroads.sim.room`): it spills to
the nearest cell within 3 steps with room and land for it, the way a building that found no room
where it came up does, and comes down only where none will take it. The price and how many
buildings move show before the click. A building costs $5,000 a population point (a house $5,000,
a block of flats $80,000), $5,000 a field, $15,000 an industry point (a factory $15,000, a mega factory $135,000), $20,000 a mine or an office
point, $30,000 a shop point or a port, and a skyscraper $1,000,000; one-off buildings, the
novelties and the St. Peter's Basilica, cannot be moved or taken down, and neither station nor
track goes where one would have to. Every building moved aside or bulldozed raises people's
anger with the company, W (`railroads.sim.anger`), by 1, and each point of W makes moving or
bulldozing a building 50% of its price dearer, added up and not compounded: at W = 2 it costs
twice its price. The player's own buildings, all of whose shares they hold, cost the plain price
and raise no anger, and leave a cell after the others of their kind; a building they own only
part of counts as anyone else's, and track and stations never count. W cools on 1 January of
every year divisible by 5, to W − ceil(log2(1 + W)): three buildings moved leave W = 1 after the
next cooling. The player is told when it cools, and the reports show W, what moving a building
costs and when it cools next. The bulldozer clears a whole cell, buildings at ten times those
prices, so clearing farms is no cheap way to steer where food goes, track
for a quarter of what it cost to lay and a station for $5,000, buildings the player owns too. Set to
Tracks only, it takes up just the player's track in the cell, bridges and flyovers too, for that
quarter and no anger, and leaves everything else standing. A station can be
moved from its window: it costs a new station and clearing the new cell, its trains, name and
goods go with it, and it starts again at level 1 with no extra storage. For track,
click where it starts and then where it goes; while choosing where it goes, the planned track shows
as the real track would look, greyed out, once the pointer rests on a cell for a moment. `railroads.sim.routes` plans the cheapest way that
turns at most 60 degrees per cell, through edges or corners, bridging rivers and lakes and
tunnelling through mountains, and makes room the same way. Each bend costs it as much as 0.6 of
a cell of new track, so it runs straight and turns seldom instead of zigzagging. Every building it would have to move out of the way costs it as much as 2.5 cells of track, and half a cell more for each unit of room the building takes, so it goes round farms, works and towns rather than through them. Buildings sharing a cell with track stand beside it, at least a quarter of a cell from its middle. While the track tool is on, the bar
chooses single or double track and, once an electric engine is on sale, whether it is electric,
or, once the maglev is on sale, maglev.
Track lays only along the way it was
planned: started on track already laid, its first piece branches off where that track runs on,
turning at most 60 degrees, so trains can run from one onto the other; ended on track, its last
piece joins it the same way, facing the way the new track was heading. A dead end there turns
to where the new track goes rather than staying as a stub, for no more than the difference in
price. Where the way crosses track it crosses it in one cell, and running along track already
laid costs the planner half as much as new track, so it follows a line rather than laying a
second one beside it. The track it runs along is widened or electrified to match, for the
difference in price, so laying electric track along a line electrifies it, and laying maglev
track along it raises a guideway over its rails, which stay; rails laid along a guideway run
under it. An open end with no
track runs straight on across its cell. While placing a station, and when the
mouse is over one, the cells it hands goods out to (1 cell around it at the first level) are shaded orange, the areas of
other stations pink, cells two stations share grey and the stations themselves blue, with a blue
line round the cells it gathers from (3 cells at the first level), washed blue. A card beside it shows
the first month a station placed there would have, joined to another: its supply, what it would
gather, and its demand, what the buildings it hands out to would still want of it. The month's trade is
run on trial round the cell (`StationTrade.first_month_steps`), the stations there taking their part, so
the player sees how much it hands out on the spot and how much is left for trains. Where works make
some of it out of what they had in stock, the card also tells what is left of that later, by a month
run on trial with their stocks empty. A right click cancels whatever is being built;
with nothing being built it opens the details of a cell: its land, points, and every building
with what it makes and needs and what it got and gave last month. While they are open, the map
draws a gold border round how far the cell's goods go on their own (6 cells) and washes lightly
the cells in it with a building that needs any of them. Over them run the lines of what the cell's
buildings traded last month: red from every building and station that brought them anything they
need or take as a bonus, green to every one that took what they made, with glints running the way
the goods went and the goods' icons on them. A works may live for months off what one train brought,
so red lines also come from wherever what it still had in stock came from, the oldest used up first
(`railroads.sim.stock_sources`). Left clicking a station opens
its summary instead, the one that shows once the mouse rests on it, with a button opening the
station; right clicking it, anywhere on its picture or on its name, opens the station at once: its level and reach, its stockpile, waiting passengers and mail, demand and
the trains that call there, with its reach shaded on the map. There it can be raised a level,
up to level 5 (see the money above), each level up to level 3 handing goods out and gathering them one
cell further (from 1 and 3 cells up to 3 and 5) and each one above it adding a platform, and given more storage, 2 more cars of every good each time for the first three, then 3 for the next three, 4 for the three after and so on,
the first for $10,000 and each next one for twice the last.

The bar also opens the Trains window (T) and the Stations window (S). The Trains window lists
the trains on the left and shows the chosen one on the right: what it pulls, each car filled by
its load, and its route as a table of stops. It buys a steam engine and sets its stops from the
stations. Each stop has its own
cars, up to 5, which the train pulls when it leaves that stop for the next, so the way out and the
way back can carry different goods; a car of the second generation, the base the others grow from (the
Cars tab of the help lists them all), holds 34 of most goods (fruit, grapes, logs and wood chips
among them), 5 of precious goods, 13 of heavy ones, 8 cattle (which pay twice their price
delivered), 34 passengers, 21 of mail, 55 of semi-bulk goods (potatoes, sugar, planks, oil, fuel,
chickens and others) or 89 of bulk goods (grain, rice, maize, soybeans, bread, coffee, refined
sugar, coal, iron ore, sand, clay, limestone, salt and fertiliser). Every car costs $8 times the
Fibonacci number of its generation (1, 2, 3, 5, 8, 13 and 21 for generations 1 to 7), and $1 more
for every 10 it holds, each time the train leaves a stop with it, loaded or not, but not a stop where it only takes on
fuel: a bulk car of
generation 1 (55) costs $13 a trip, of generation 2 (89) $24, of generation 7 (987) $266, and a
dining car its generation's price alone. A new train
starts at its first stop. The window shows what the train pulls
now. The Stations window shows what every station holds, what trains brought and what it gathered
together, with what came last month, what the buildings around still want and the passengers and
mail waiting there, with a button to look at the station; clicking a name opens the station. Trains
(`railroads.sim.railway`) run along the track at 24 cells a month on the flat at 60 km/h, slower on
hills, and slowed by what their cars weigh against their engine's pull, as above. On the pixel map
(`railroads.ui.pixel.trains`) a steam engine with its tender leads the cars, each drawn as pixel
art from a small model of boxes and cylinders for 24 headings, so they turn with the track, at
twice the map's art resolution: a car of its own for every good: red boxcars for goods and
cans (with an orange stripe), grain and sugar hoppers, low wagons heaped with apples or dates,
yellow banana vans, hoppers for coal,
flatcars with logs or steel beams, and puffs of smoke from the chimney. Closed cars show an open
door when empty, open ones their bare deck. Track is drawn into the ground as a model too:
its bank and ballast, sleepers and rails, timber decks over rivers and lakes, and portals where
it enters mountains, rounding each turn at the middle of its cell. All the ballast goes down
first, then all the sleepers, then all the rails, so pieces meeting in a cell make one junction,
where a branch curves away from the line on long timbers, or a crossing, with the rails of both
running through. Double track
is two tracks side by side that close up where they run into single track, and single track
branching off double leaves from its outer track on that side. Electric track has a wire over
each track and a galvanised mast beside it every cell, on its far side, reaching over to the
wires, which are pulled down onto a heavier, stayed mast where they stop. Zoomed
out, trains and track are plain shapes: two rails for double track and a dark wire beside
electric track. A maglev guideway is a pale concrete beam with a darker side, darker edges and a
groove down its middle, on pillars high over the ground and any rails under it, casting its
shadow below; maglevs ride on top of it, and a station shows it over its track where a guideway
comes in. It runs before whatever stands behind it, stations too, and only what stands before it
hides it. Its signals are colour lights on slim grey posts off the side of the beam.

At each stop a train unloads its cars, takes on that stop's cars and fills them from the station's
stockpile. Cars can be dragged into another order, and a good dragged onto an empty place makes a
car of it there, as clicking the good does. From the second era a good dragged onto a car
lets it take that good too, up to three goods of any supply tiles, such as wheat and apples or
coal and grain, and such a car takes whichever of its goods pays best at the next stop. A plus over
each car adds another like it behind it, with its goods and its lock. A lock over
each car says whether the train waits there for that car to fill; a big lock at the head of the cars
locks or frees them all, and all are free at first. A train with locked cars waits until they are
full, topping them up and the free ones too as the station gathers more, and a locked car of several
goods takes one the station can fill it with: of several, first one the station has no more room
for, then one filling at least 70% of its room there, and of goods as full, the one a full car of
which pays best at the next stop. Cars choose from the front, and each takes only a good its engine
can pull it full of on top of those in front; one with none light enough stays at the station
(`docs/loading-cars.md`; in the game the Loading cars tab of
the help and the (?) over a schedule's stops). While the player sets up a schedule, from a change of its stops
or cars, or at once while it has no cars, its trains wait at their stops; Done, leaving the schedule or closing the window
lets them go. The map beside its stops shows where it runs as a broad line, its stops numbered in
the order the trains call at them and a disc for each of its trains; clicking a station adds it as
a stop, and resting the mouse on one shows its supply and demand. Pointing at a good to load or a
car shows by every station how much of it comes there a month, in blue, and how much is still
wanted there, in brown, both on average over the last three months. While a schedule has only its
first stop, its card shows what that station has to send on, to look for where it is wanted. Trains run through
stations on the way that are not among their stops, and can turn round in any station, but not on open track. Each time a train sets off it takes
the shortest way to its next stop over all the track there is. Trains keep out of each other's way
by block signals: semaphores, striped red and white, stand wherever track leaves a station, runs
into a junction or crossing, changes from single to double track, or where the two tracks each way
of quadruple track come together at its ends, each on the right of the track it is for. A train
runs on past a signal
only once the way beyond it is set for it, up to the next signal where it could stand without
blocking anyone but trains following it, with room there for all of it that no other train has
been promised: in a station, which holds any number of trains, as a train standing in one holds
no track outside it, or wholly on double track behind every train set the way there ahead of it,
never on a junction or single line. A train kept back only as there is no room for it says it
waits for room behind the train ahead. Until then the arm lies level and the lamp shows red, and the train
stands before it; once the way is set the arm rises and the lamp turns green. Trains get the way
in the order they asked, so the one that has waited longest goes first and none waits for ever;
but as a dispatcher would, a train that could not go anyway, as a third train holds some of its
way, does not keep the track from a later one that can go now, unless that one would follow the
third train onto its track, as trains one after another one way would on a single line.
A train asks for the way on when it comes within 2 cells of the end of the way set for it, so it
finds the next signal clear without slowing when the track is free. Within stations, and on double
track for trains going opposite ways, trains pass each other without stopping. On quadruple track a
train takes the track each way that no train ahead runs on, even one it followed onto it, and stands
on it short of where the tracks come together until that way is set for it, so a quicker train
passes a slower one there. Quadruple track running into a station keeps its two tracks each way
right up to it, so two trains each way come in or leave at once. A train may follow
another going its way onto track that one holds, single line too, as long as wherever they all
stopped it would stand in a station or on double track; a train waiting to come the other way
keeps later trains from joining, so it is not kept waiting for ever. A running train's Go first
button puts it first in every queue at the signals until it reaches its next stop: it gets the way
on before any train waiting there, and takes back the way set for a train that has yet to come to
it, as long as that one can still stop short of it and stand clear; it never passes a train ahead
of it or runs into one standing on its way, and stands clear as any train does. Should trains
still come to wait on each other in a ring, each for the next and the last for the first, after
about a day one of them gives way: of those holding a way set ahead of them that they have not
come to, the one that has waited least at signals gives it back and asks again behind the others,
and says it broke a deadlock with them. Each month buildings first hand out what they make on their own,
everywhere on the map, the nearest first, up to 6 cells away: nothing is lost on the way, but a
building can take less of a maker's month the further it is, all of it in the same cell, then 13,
8, 5, 3, 2 and 1 twenty-firsts of it from one to six cells away. Goods that go only by wire
reach further, each ring's share two Fibonacci numbers higher (`WIRED_SHIFT`): all of it up to two
cells away, then 13 down to 1 twenty-firsts of it from three to eight cells away. Then each station that
track joins to another station hands what it holds, what trains brought and what it gathered, to
buildings within its reach (1 cell at the first level), nearest first, earning freight for each
unit, and takes the spare goods no building took that buildings made within 3 cells into its
stockpile, for trains or to hand out the next month; goods handed out on their own earn the player
nothing. A station on its own, with no track
to another, does nothing. A station holds each good up to its cars' worth, 5 cars for each level and 2 for each of the first three storage
upgrades, a car more for every three after, each car the era's car for that good (a level 1 station holds 5 cars of coal, 445 units
in 1850), what trains brought and what it gathered together, so
one good piling up never blocks the others; a train unloads only what fits and keeps the rest aboard if its next leg pulls a car for that good,
otherwise the rest is lost. Goods a train brought beyond what the area can use in a month can be
loaded onto another train, so hubs can pass freight along. Freight remembers where it came from:
back at its own station it just returns to the stockpile, so shuttling goods around earns no
more than leaving them there.

Buildings grow as each month turns over. Whenever that changes something within reach of a
station (3 cells), a card for the month appears along the right edge of the map
(`railroads.sim.summaries`): how many buildings went up and came down near how many stations.
Clicking a card opens what changed, station by station, and outlines those cells on the map;
a right click dismisses it. As many of the newest show, five at most, as there is room for over the
buttons above the minimap, and a line counts the older ones.

The top bar shows the date over the era and runs the game at x1, x2, x3, x6 or x10 speed (`SPEEDS`),
- and = stepping down and up; the pause button or Space stops time while you build. From its middle
hangs a board with the cash over what last month left, or in debt over the months left, and the
company's worth over its goal. At its right end are the supply and demand boards (Y), the reports
(G), the help (H) and the Menu (Esc with nothing open), which holds the saves (F5), the sound and the
way back to the main menu. In a narrower window its buttons show their icons alone, then the goal
leaves out its year, and in one under about 700 pixels the board hangs below the bar. The buttons
that work the map stand above the minimap in the corner: finding buildings (F), zooming, the map
overview (M) and the world map (W), over those of the lenses. What just happened, such as an
autosave, shows on a plate under the board for a few seconds. What is under the mouse shows in a
strip at the top of the map, and below it a small card lists the buildings in that cell, one to a
line, each with how satisfied it is and the icons of what it makes and needs.

Chances are kept up to date as buildings come and go, and cells are drawn by thinning, so a
month costs about as much as what grows in it.

A new map grows for a thousand years before play starts, from 850 (`--years` changes that);
`railroads.mapgen.seeding` runs it. In play the calendar (`railroads.sim.clock`) runs from
January of the year the history reached, 1850 after a thousand years, and on for ever, a month
every two and a half minutes: a hundred hours at normal speed from 1850 to 2050. Summer Games
come every four years from 2024 on. The map keeps growing each month.

## Sound

The game is heard as a model railway in a living room: soft wood, brass and steam, never beeps.
Every sound is RailHub's own, made by the game from the physics of what makes it
(`railroads.ui.sounds`) rather than recorded, so the web game downloads none; they are free to use
under [CC0](https://creativecommons.org/publicdomain/zero/1.0/), listed in `CREDITS.md`. Windows
click as they open and close and buttons as they are pressed; laying track taps a hammer, a new
station rings a bell and bulldozing thuds. On the map a building coming up ticks, a train sets off
with a whistle and is paid with coins, each heard only while it is on screen, quieter zoomed out,
and none more often than it allows, so ten times the speed never becomes a din. Sound starts on
and quiet; the speaker in the Menu and in the main menu mutes it and sets its volume, kept between
games. A browser lets the game sound only after the first click or key.

## Map data

Maps are built from these sources:

- Elevation for new games: Mapzen terrain tiles on [AWS Open Data](https://registry.opendata.aws/terrain-tiles/),
  made from SRTM, GMTED2010, ETOPO1, EU-DEM and others
  ([attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)).
- Elevation for Poland: NOAA ETOPO1; for the other baked maps the terrain tiles above, 1 arc-minute (via NOAA CoastWatch ERDDAP, dataset `etopo180`).
- Sea, lakes, rivers and deserts: [Natural Earth](https://www.naturalearthdata.com/) 1:10m,
  public domain. Rivers running less than 200 km on the map are left out.
- Minor rivers: [HydroRIVERS](https://www.hydrosheds.org/products/hydrorivers) v1.0 (Lehner and
  Grill 2013), free for any use: every reach draining at least 1,500 km² that isn't a Natural Earth
  river already.
- Temperature: a climate rule from latitude and height that works anywhere in the world.
- Forests: random placeholder patches until a land-cover source is added.
- Station names: [GeoNames](https://www.geonames.org/) cities500, every place with more than 500
  people, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Without it stations are
  numbered.

The game reads the elevation, the shapes and the places from `world/`, which is in the repository
(about 120 MB in some 4,500 small files; `railroads.mapgen.world_files`): one file per elevation
tile and per 5° square of shapes, of minor rivers and of places, so a map reads only the few it
needs. The desktop
apps ship the whole folder, so random places work offline; the web game downloads each file
beside its page as a map needs it, half a megabyte or so for a random place.

To rebuild `world/` or the baked maps, set up the source data in `data/` (not in the repository)
once:

```bash
mkdir -p data/raw && cd data/raw
for f in ne_10m_ocean ne_10m_lakes ne_10m_lakes_europe ne_10m_rivers_lake_centerlines ne_10m_rivers_europe ne_10m_geography_regions_polys; do
  curl -O "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/$f.geojson"
done
cd ../..
```

Then build the elevation database (about 70 MB download, resumes if interrupted):

```bash
uv run python tools/build_elevation_db.py
```

Download the minor rivers (544 MB, 2.2 GB unpacked; `tools/build_world_streams.py` keeps 20 MB
of it):

```bash
mkdir -p data/raw/hydrorivers && cd data/raw/hydrorivers
curl -O https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_shp.zip && unzip HydroRIVERS_v10_shp.zip
cd ../../..
```

Build the place names stations are named from (about 14 MB download):

```bash
mkdir -p data/raw/geonames
curl -o data/raw/geonames/cities500.zip https://download.geonames.org/export/dump/cities500.zip
uv run python tools/build_places.py
```

Then cut all of it into `world/` (about half a minute):

```bash
uv run python tools/build_world_files.py
```

and, to rebake the start maps (all, or the keys given) and the world picture for the minimap:

```bash
uv run python tools/build_start_maps.py
uv run python tools/build_world_map.py
```
