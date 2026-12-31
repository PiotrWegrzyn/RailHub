# Guiding principles

The ideas every rule of the game should follow, the most important first.

1. **The land decides where producers come up.** Farms, orchards, fisheries, mines, quarries and
   mills appear more often where the land suits them, and stand for as long as the land is theirs.
2. **Producers decide where consumers can survive.** Homes, shops and works live where what they
   need is made within reach, and die out where it is not.
3. **The player is rewarded for making people and industry more satisfied by building efficient
   flows of goods.** Trains pay for bringing goods to where they are missing, filling the gaps in
   the markets, and what they bring makes the places they serve grow.

## How the game is made

The ideas every change to the game should follow.

- **The game is a simulation, not a script.** Towns, works and prices come out of simple rules of
  land, needs and deliveries. Results are never set by hand: when something is missing, the rule
  is fixed, not a building put in.
- **One rule, no exceptions.** Numbers follow from formulas, such as an amount from its worth in
  dollars or a level from merging two. An exception for one good or one building means the rule
  is wrong.
- **Everything is open and can be explained.** The player can always find out why something came
  up, stands still, costs what it does or does not grow. There are no hidden limits or secret
  multipliers, and every number sits at the building it belongs to.
- **The player earns from what they add.** Money comes from filling the gaps in the economy and
  from what would not exist without the player's railway, never from distance alone.
- **Hard but fair.** Costs keep the player under pressure; every choice gives something and takes
  something, and no option is pointless. Micromanagement pays, and technology takes it off the
  player over time.
- **Reality inspires, fun decides.** History, geography and technology are real where that makes
  the game interesting; prices and amounts reward doing hard things rather than copy the real
  world.
- **One world: a moving model railway.** One style, one scale measured by houses and one model at
  every zoom. The look tells what a thing is: a works' colours match what it makes and its
  tier, and a building's size what it holds.
- **The game runs smoothly in the browser.** The web build is the main platform, and every new
  mechanic has to fit in it.

## The goal

- The player's aim is what their company is worth: its cash less any debt, its shares at what they
  would fetch today, and half of what its stations, track and trains would cost today.
- Each difficulty sets one target for 1 January 2050; the game says when it is reached, and on
  that day whether it was. It also sets what goods pay, the same price list times a factor all
  game: normal 1.0, easy a quarter more and hard a quarter less, as the new game menu says.
- Debt is allowed but not for long: six months in a row begun with the cash below nothing bankrupt
  the company. The player is warned the moment the cash goes below nothing and sees the months
  left.
- The game never ends on its own: the target for 1 January 2050 is a measure, not an ending, and
  play goes on after it. Only going bankrupt ends a game.

## The rules that follow from them

- The player earns only when buildings take goods out of the player's stations. Goods handed out
  on their own earn nothing, so the money comes from what the player adds to the local economy:
  a station is an investment.
- Value comes from scarcity, not distance: buildings take from a station only what they are short
  of. Everything a station hands out earns its freight, a fifth of the good's market price, one
  price for every unit, what trains brought and what the station gathered alike; cattle, hard to
  haul, earn twice that. Passengers and
  mail pay their freight up to as many as the buildings around a station want, as many as they
  send a month and what was left of that over the two months before, and nothing past that.
- Buildings hand out what they make to the buildings around them on their own, everywhere on the
  map, the nearest first, up to six cells away. Nothing is lost on the way, but the further a buyer
  is, the less of the maker's month it can take, by the Fibonacci numbers: all of it in the same
  cell, then 13, 8, 5, 3, 2 and 1 twenty-firsts of it from one to six cells away.
- Goods that go only by wire reach further: every ring's share is two Fibonacci numbers higher, at
  most all of it. All of it up to two cells away, then 13, 8, 5, 3, 2 and 1 twenty-firsts of it
  from three to eight cells away.
- Only what is left after that goes to a station within reach, the nearest one first, stations as
  near sharing it by the room they have left; stations never take a good the buildings around
  could have used.
- A station hands out all it holds, what trains brought and what it gathered itself, the same
  way buildings hand out their own goods: the player's own buildings first, then the nearest
  first, buildings as near sharing by how short they are, but without the falloff within its
  delivery reach. Where a starving building stands decides whether it is fed.
- A station not joined by track to another station gathers and hands out nothing.
- A station holds each good up to its cars' worth: 5 cars of it for each level and 2 for each of
  its first three storage upgrades, a car more for every three after (3, then 4), counted in the
  era's cars for that good, so stations hold more as cars grow.
- The player can buy shares of buildings, a thousand to a building, traded 100, 200 or 600 at a
  time. With 60% of a building's shares the player controls it: a big gold dollar hangs over it and
  stations serve all of it first; more shares only raise their part. No bonus good asks who owns a
  building: limestone and machinery work on every farm alike. A whole
  building costs ten years of all it makes at full satisfaction, two thirds of that at none
  and twice at 200%, by how satisfied it was over the last quarter, and shares bought can be sold
  only five years later. The player's part of what it makes goes into the stations around it
  first, before anything is handed out, and the stations buy it from the player at the market
  price as it goes in. A train of the player's waiting at the station to load it gets it before
  any building around does. With control the player can reserve a building's goods: their part
  then waits at the stations for their trains alone, and no station ever hands it out.
- The demand at a station counts only what the buildings around it were left short of after the
  goods handed out on their own.
- Buildings come up at their base chance anywhere the land allows, the likelier the more of what
  draws them stands around, and breed by the square of how satisfied they are: half satisfied a
  quarter as fast, at 150% more than twice as fast. What stands around decides where a building
  first comes up, not how fast a satisfied one breeds, so a fed works grows as well in a town as
  out of it. Only homes breed the more the more of what draws them stands around, so that they
  gather into towns. What keeps a building away cuts both, counted in doublings like what draws
  it: one person beside a steel mill halves its chance, three cut it to a third.
- Every kind of building has its own breeding number, written at it: the chance each satisfied
  building of it, a big one counting as the works it merged from, adds of another of its kind.
  Most works are set so that a single one kept 80% satisfied from 1850 grows into a mega one by
  about 2040, heavy industry, kept away by the people beside it, so that it grows as fast at the
  edge of a town, sawmills two thirds as fast, and pits so that one whose clay all goes brings
  another about every 60 years and one whose sand all goes about every 20. Clay and sand pits breed into the
  cells beside their own too, so that the works wanting them can be fed where they are fetched.
- Producers of what the land gives never starve to death; fields go only when a town grows over
  them. Churches stand too, whatever they go without. Homes starving for ten years die out,
  everything else after thirty.
- A processor is satisfied only by what it makes and sells and by the bonus goods it builds
  with, the building materials every works takes but those that make them, never by a full
  stockpile.

## Economy

- Margins shrink as the world fills up: supply grows far faster than demand, so a unit earns less
  and less, and to stay profitable the player has to carry more for less, investing well enough to
  keep buying the newest trains.
- Supply and demand grow by tiles: every good belongs to a tile on two boards, supply and demand,
  but faith, entertainment and planes, which belong to none: what they are worth and how much of them is
  made and wanted never change.
  Every year two supply tiles and one demand tile go up a level, the ones the player picks, the
  lowest for picks not made, and no tile gets more than two levels above the lowest on its board.
- As a year turns the game waits for the picks: production cards first, then consumption.
  Each level adds a flat share of the tile's base, not compounded, by good and period.
- The two boards do different things: supply tiles put buildings on the map and bring new
  engines, demand tiles open the rest of what is new. A demand level opens new kinds of building,
  new needs of the buildings already there, new ways of making things and new bridges, and a
  supply level new engines, each at the level the world reaches about when it came about in
  history, such as nitrogen works when farms start to want fertiliser and gas for coal at steel
  mills in the 1950s. Nothing opens by the calendar alone.
- Every supply level puts up buildings drawn from its tile's pool, the makers of its goods: three
  farms and one of every other tile. How likely each building is to be drawn is set by hand, in
  percent, and shown on the tile's card. What can't come up on the map
  leaves its odds to the rest, and a kind that has newly opened is put up for sure by its tile's
  next level. The land decides where it goes up: where its kind would first come up, never where its
  kind breeds, so supply levels do not crowd into the works the player feeds.
- Coal winds down from about 2000: from coal supply level 31 every level closes two coal mines
  instead of opening one and makes less coal, so coal earns more.
- Supply raises only what a building makes and demand only what it takes, never both: more supply
  makes more from the same inputs, more demand takes more for as much.
- Eras come when every supply tile reaches a level, each with a generation of wagons and new tiles,
  which start at the lowest level on each board. No tile ever closes, coal included: it only
  winds down.
- Prices follow a price list, not a market: a tile's demand over its supply decides what a unit of
  its goods earns, it changes only when a tile goes up, and the player sees what a pick does to it
  before making it.
- Prices start high and fall to about a fifth over the game: at the start little is made and
  little happens, so what there is pays well, and the more the world makes of a tile's goods the
  less each unit earns, half as much for every doubling, besides its demand over its supply.
  Buildings make about five times as much by 2050 as in 1850.
- At the start everything pays and everything is short, food most of all; growing towns make
  demand, and someone to sell large amounts to.
- Most money comes from the needs of grown homes, not from food or passengers.
- Goods fall into categories of need: food, common goods, heating, building materials and drink.
  Any kind of good in a category meets that need: sugar, salt, coffee, tea, cocoa and cola are
  food, goods and tools common goods, and homes want them only as that. Planks belong to none, so
  that they are left for the works that make things of them.
- Base goods are needed; comforts and novelties, such as newspapers, chairs or beer, are only a
  bonus. Every home must have food, heating, building materials and common goods,
  tenements and blocks of flats luxury goods too, and diesel for their cars once cars come;
  drink, faith, entertainment and the rest are bonuses.
- What a building must have counts by how much it matters to it: its needs in order of
  importance weigh 8, 5, 3 and 2, by the Fibonacci numbers, and each one after them 1. A home
  weighs its food most, then heating, building materials and common goods.
- Every home takes work as a bonus, as it does entertainment. Everything but homes and churches
  makes some, farms, bakeries and taverns a little and factories a lot, and hands it to the homes
  up to eight cells around by wire, like faith. A building makes it by how satisfied it is, all of it
  at 100%. Work adds a little to a building's weight, a
  quarter of a doubling for every five a month, but nothing to its worth or the price of its
  shares.
- What buildings must have is handed out before any bonus, both by buildings on their own and by
  stations, so nearby homes don't thrive on extras while those further off go short. Homes want
  twice what they must have; the second half is a bonus.
- Goods are handed out from the most valuable to the cheapest: meat before wheat.
- Local needs come first: a station does not take away a good the place it was made is short of.
- Satisfaction counts what actually arrived; bonus goods can lift it above 100%.
- Buyers are hard to satisfy in full: demand is bigger than supply, so bringing more always pays.
- A train can always unload; goods are used up the moment they arrive.
- Only what went over the player's track earns money.
- Prices are not meant to be realistic: they reward doing something hard. Hauling food and raw
  goods pays little, about enough for the stations and track; passengers and processed goods pay
  the most, since most of their demand and people exist because of the player's network. Every
  further stage of a chain pays more. What a building earns a month at full output matters more
  than the price of a unit.
- Every car costs something each time it leaves a stop, loaded or not, more the bigger it is, so
  short, well-managed trains pay; a stop where it only takes on fuel costs nothing. A newer
  generation of car costs more by the Fibonacci numbers, 1, 2, 3, 5, 8, 13 and 21 times the
  first's: cheap at the start, dear at the end.
- A home that grows wants more of everything: its reward for growing is that it uses more.
- Blocks of flats are the reward: they take a lot of the late goods, such as cars and appliances;
  tenements take the same things, but less for each person living there.
- So a demand level brings something more than its share: cars and appliances first for tenements and a level later for houses, leather for furniture makers'
  upholstery and later for car seats.
- A bonus input raises output but never replaces the main input.
- A works that can make by more than one recipe shares one month between them, as a textile mill
  weaving silk into luxury goods makes that much less clothing: the dearer recipe goes first, as
  far as its inputs allow, and the other gets the time left. What fills one category shares one
  cap.
- Raw goods are worked before buildings use them: logging camps fell logs, and only a sawmill's
  planks and wood chips go to other buildings. Wood-burning engines burn logs as they are, and
  homes until coal takes over, about 1890; homes eat chickens as they are.
- Power plants turn their fuel into electricity and hand it out to the buildings around them as
  heating, like any good. Electricity goes only by wire: no station stores it and no train carries
  it, so bringing a power plant its fuel warms the town around it, up to eight cells away.
- A butcher cuts from every animal its worth in meat, three times over: far more from a head of
  cattle or a pig than from a chicken.
- A boost of a works either makes more from the same inputs or lets it take in more of them, as
  machinery and diesel let a sawmill saw more logs, still a plank from every log.
- Hard chains, with many inputs, make few but valuable goods.
- Works come in three kinds: multipliers make far more of a kind of goods than they take, worth a
  little more, in more cars (bakeries, butchers, canneries); refiners make about as much, worth half
  as much again (sawmills, sugar refineries, steel mills); concentrators take a lot and make a
  little, worth much more, in few dense cars (distilleries, wineries, jewellers).
- A work is weighed by what it makes against what it takes, in doublings: three quarters of those
  in how many more units it makes than its inputs that meet a need on their own, counted only where
  each unit made does too (food, drink, heating, common goods, faith, entertainment), plus those in
  how much more they are worth, plus half of those in how many fewer cars they fill (what goes by
  wire fills none), plus a quarter of those in how far its trade (below) is above
  $2,220 a month, or minus where it is below. A common work gets about one doubling, a rare one
  two, an epic one three and a legendary one four: a multiplier earns a little more than it takes,
  a concentrator about three times as much.
- What the railway earns on is a building's trade: the worth of all it takes and all it gives in a
  month at full output, at 1850 prices, the same measure for a farm that only gives, a works that
  takes and gives and a power plant that only takes. Its rarity sets how big it may be: up to about
  $5,500 for a common building, $16,700 for a rare one, $44,600 for an epic one and more for a
  legendary one. Trade is an advantage like any other: a building with few others, like digging a
  hole and filling it again, makes up for them with a big trade, and a bakery's small trade is made
  up for by the food it multiplies.
- A building with only one side, a raw producer that only gives or a buyer that only takes, is
  weighed by that side: one doubling for needing nothing brought or giving nothing back, plus half
  of those in how far its trade is above $885 a month, plus half of those in how far a full car of
  its goods is worth more than $6,680. The bonus goods it takes count in its trade. So a power
  plant swallowing one dear good by the trainload is a great buyer and a house wanting a little of
  everything a poor one.
- Every building loses half a doubling for every doubling of the kinds of goods it must be
  brought, bonus goods included: a farm wanting a little lime, machinery and fertiliser is harder
  to serve than a power plant wanting coal alone.
- A building's rarity is how many of its kind stand on a typical map, measured on the land it can
  stand on, and sets its target in the weighing; a building more than three quarters of a doubling
  off its target is put right, by its price by at most a quarter and the rest by its amounts.
- Epic and legendary buildings never die out: once up, they wait for what they need. Only blocks
  of flats go as every home does, once they have starved for ten years.
- Wheat and rice are what towns grow on: the most food for the least money, best baked into bread
  or fed to animals. Potatoes, fruit and grapes earn more a month and feed less.
- Works grow by merging: three works of a kind become a big one and two big ones a mega one. A big
  works takes at least half its hex and a mega one the whole hex. A big works gives three times
  the points of a small one and three and a half times its output, a mega one six times the points
  and two and a half times a big one's output, and a rarity rarer: a big works one and a mega one two, at most legendary.
- Whatever way a building comes up, once it stands it looks at what stands within two hexes:
  where enough of its kind stand with it, they make the next size up, as many taken in as the
  merge says, and the new one looks again, up the whole chain, homes, works and fisheries
  merging into a port alike. A merged works goes up in the cell best suited to it of those its
  works stood in: where its kind would likeliest first come up.
- Towns start from simple local food makers, such as bakeries, not from farms.
- Churches make faith and venues, such as taverns, clubs and theatres, entertainment, from what
  they burn and pour; like electricity, these go only by wire, to the homes up to eight cells
  around them, as bonus goods.
- St. Peter's Basilica is the one miracle: always satisfied, it hands out faith, bread, fish and
  wine whatever it gets.
- Homes, shops, works and all else that sends passengers and does not grow from the land make towns.
  Whenever one is built, it and every such place next to it take the colour sending the most
  passengers there, and any other town with a place there joins that colour whole, so towns that
  grow into each other merge. Fields, herds, woods and mines never join two towns: right beside a
  town they belong to it, further off to none. A river up to two cells wide doesn't split a town:
  the places on its two banks count as next to each other. Stations belong to the town around them, checked every year, and passengers and mail only
  travel between stations of different towns.
- Infrastructure the player owns, such as power plants, has to pay off by making a lot.
- The world moves through history: dated events (wars, crises, inventions) change what is
  wanted, made and paid. Each one is news the player is told of, with what it changes, so nothing
  shifts unannounced.
- History is the same in every game, apart from what happens only in one part of the world, such
  as the market opening in the old Eastern Bloc in 1989.
- Where an amount is set by worth, it is worked out from the good's price, so a new price rescales
  it on its own: a port's monthly amount is its tier's worth in dollars over the good's price.
- What the buildings around a station want of passengers and mail lasts three months: whatever
  was left of it in the two months before is added to the current month's, the oldest used up
  first, and older than that it is gone.

## Trains and technology

- The game is hard: its costs keep the player under pressure.
- Technology is earned only by delivering goods of its category, more for every point of the
  buildings of that tree the player owns.
- Technology takes micromanagement off the player over time, with bigger cars and cars of several
  goods, so they can move on to the next needs. A car can take whichever of up to three goods the
  player drops on it, of any tiles, coal with grain too, but none takes a whole kind of goods: what
  a train carries is the player's choice. With its lock shut it takes one that fills it: first one
  the station has no more room for, then one filling 70% of its room there, and between goods as
  full the one that pays most. Cars weigh what they really load: from the front, each takes only
  what its engine can still pull it full of, and one with nothing light enough stays behind.
- Physical limits shape the network: a train's fuel range makes the player build refuelling stops.
- Running an engine costs the same every year. A station, its levels and its storage cost a fifth
  more with every era, and a station costs 2% of its level's price a year to keep: what building it
  costs at level 1, what the last raise costs above that, at this era's prices.
- The player can see why numbers changed: charts and breakdowns of prices and spending.
- Track is a network, not links from A to B. A train always takes the shortest way through it and
  may turn round at a station.
- A train pulls several cars, not one: car sizes are chosen so a usual run fills several.
- Trains do not pass through each other: one stops and lets the other by. Every train speeds up
  gradually, a better one faster.
- Trains never lock each other up for good. A station holds any number of trains, so one standing
  in it holds no track outside it; trains waiting on each other in a ring are freed by the one
  that waited least giving back its way; and a train still partly in its station whose way ahead
  is taken goes back to its platform and leaves the other way.
- Waiting for a full load is set car by car: every car has its own lock, and one lock at the head
  of the train shuts or opens them all. A train waits for its locked cars until they are full or
  its engine pulls no more. Trains waiting at one station load in the order they came: the first
  fills up before the next takes any of the same goods.
- Changing a train's cargo or route does not break off its run; the change applies from its next
  visit.
- What a train's cars and goods weigh slows it, but never makes it cost more to run or shortens
  its range, which would confuse the player.
- How fast a train picks up speed depends on its engine, not on its cars.

## Engines

- Every engine is a real model, with its real name, year and top speed; its pull and cars are fitted
  to the game. Where real numbers and a steady order disagree, the order of sale wins.
- Each generation and kind of engine is a trade-off with strengths and weaknesses; no option is
  pointless.
- Once open, an engine stays for sale. The player is shown first the two newest of each line, on
  plain track and on wires.
- Every engine costs what it is worth by one formula, not by its generation: $5 a point of power,
  rounded to whole thousands, or whole five hundreds under $10,000. Its power is the mean of three
  figures, each against the Planet's, times the Planet's 2,189: its economy, its pull in tonnes times
  one plus 0.3 of the natural log of one plus its cars, over what a cell costs it; its work, its pull
  times the mean of its top speed and its speed pulling all it can; and its quickness, that mean
  speed times a little more for a long range and for getting up to speed soon.
- An engine should be no cheaper than the one before it on the same fuel, and the price never
  jumps far from one to the next. This is tuned by hand, not checked by a test.
- Every engine costs a set amount to run a cell, the same loaded or empty and in every year: no
  fuel market and no fuel bought at stations. What it runs on, coal, wood, diesel fuel, heavy oil or
  electricity, decides how far it goes and how long it stands for fuel. From the fifth era on it follows the real
  engine's power over its speed.
- Every engine has a crew, paid every month whether it runs or stands: 2 people on a light engine
  or a regional unit, 3 on a general one, 5 on a heavy freight engine and 6 on an express or the
  maglev, each paid the era's wage, $50 when play begins and $300 in the seventh era. A long train
  waiting for a load costs its big crew, so a small station is served best by a light engine.
- An electric costs what a diesel of its day pulling as much would, less its share of the wires'
  upkeep with five trains on a line of 100 cells, at least $10: wires pay from about the sixth train.
  Its price counts that share too.
- An engine that burns fuel stands at every station while it takes it on: a steam engine 5 seconds and
  1 more for each car, a diesel 2 and half a second more. Loading goes on meanwhile. Electrics never
  stand for fuel.
- Wires cost $500 a cell over single track and $50 a month to keep, and as many times more over double
  and quadruple track as the track itself.
- An engine's pull is a fixed number of tonnes of its own and never grows with the cars: a
  freight engine pulls just a full train of coal in the cars of the era it comes in, so with the
  bigger cars of a later era it no longer manages a full train.

### Each kind has its job

- A heavy freight engine is weighed by its pull times its speed, and that for every $1,000 it
  costs. It costs a little more to run than a general engine and runs slower, and it always pulls a full
  train of coal of its era; where an era has two, one may not.
- A general engine pulls far less than a heavy one but runs faster, and it tires more when
  overloaded.
- An express is weighed by its speed and its cars, and always carries the longest train of
  passengers of its era. Where an era has two, one is faster or clearly different.
- A light engine pulls far less than a general one and few cars, runs slower, and is cheap a cell:
  about three quarters of what a general engine of its fuel costs, not to the dot.
- A regional unit carries only passengers and mail in one to three cars, for a fare half as high
  again: for small towns with few people. It costs about what a light engine of its time does.
  A unit of several cars carries its passengers in them, so no others run behind it.
- The maglev runs over every train on a guideway of its own and loses no speed to a load, so it
  is priced apart and by hand: $2,500,000.

### Each fuel has its job

- Coal and wood engines run short ranges cheaply and get under way slowly.
- Diesels run far, cost a lot to run and pull more.
- Electrics run as far as the wires, need no refuelling stops, pull less than diesels, run faster
  and get up to speed quickly. Early on they are a little more tempting, as they need a big outlay
  on wires first.

## How the map grows

- The map grows by itself; the player changes where it grows by delivering goods. Towns the player
  connects grow faster.
- The land counts only for where a building first comes up: a military outpost comes up far
  likelier in the forest, then breeds as anywhere else it may stand. Satisfaction and breeding
  never follow the land; only land that rules a building out, as mountains do most, keeps it
  from breeding there too.
- Buildings draw and keep each other away by kind: homes, food, mines, industry, heavy industry,
  entertainment, offices, churches and soldiers, counted up to two cells away, the further ring
  half as much. Heavy industry, mines and soldiers keep homes away from right beside them but draw
  them from two cells away, where those who work there live. The pull is not even both ways: homes
  two cells away draw heavy industry twice as strongly as it draws them, and heavy industry draws
  more of itself, so mills gather beside mills at the edge of town.
- Some buildings draw others: ports draw industry, airports and aircraft factories draw each
  other very strongly, and railway works go up by the towns the player's stations serve.
- One set of rules for the whole history: the years before play starts run on the same rules as
  play, with no special factors for them.
- A game starts on a honeycomb of seven hexagonal lots, as many hexes on every map, about 200 km
  across, where its place is most worth playing: on Poland round Kraków, so that it reaches the
  mountains. A random place starts on a quarter of its land, in its middle. Every hex grows every
  month, so the time to set up a game and to run a month grows with the land it starts on.
- The maps are sorted by how hard they are to build on, Balanced, Hard and Extreme, set by hand.
- More land is bought a lot at a time, each a seventh of the starting land, at Fibonacci prices
  that keep a big map hard to get. What lies past the map's edge shows before it is bought, so
  nothing in it is a surprise.
- The world has no edge but the real sea: land past the place's own map is made from the real
  world, by the same rules, as it comes up for sale.
- Land bought grows on its own from the start of history to the year it is bought, under the
  same rules, and arrives as built up as the rest. It gets only a quarter of the buildings every
  map is sure to have, and the game's novelties come up there at most at a quarter of the chance
  they had over the years played, from the same pool.
- Every map gets at least a minimum of each key building. They come up on their own first; if too
  few do, the game adds the missing ones in a random but natural place for them.
- Every building that is not unique comes up at least once in the year it opens, once the map
  makes its main inputs, and then has odds high enough to grow on its own from there.
- Only the land limits where things are made: raw producers grow where the map suits them (rice
  within 41° of the equator, grapes where it is warm), and a works or venue opens only once
  something on the map makes each of its main inputs. No vineyard, no winery.
- Unique buildings come up in some games and not in others, two or three a game. They fit their era
  and only make or use goods the game already has.
- No hidden caps: every limit on where or how many buildings come up is a rule the player can
  read in the game, with the reason a chance is zero.

## Building

- Track goes round buildings: never under them. A building in the way of track, a station or a
  facility moves aside to a cell nearby, at a high price that rises with people's anger at the
  company. Bulldozing a building angers people the same way and costs ten times as much, so
  clearing farms is no cheap way to steer where food goes; the player's own buildings and
  track do not anger anyone.
- Double track costs three times as much as single track, and quadruple track five times.
- A building taking half a cell needs a half of it no track runs into: where track runs into
  every half, none comes up, and laying such track moves one standing there aside.
- Anything can be demolished, at a price: a house costs little, a factory a lot, and unique
  buildings cannot be removed.
- The bulldozer clears everything in a cell or, as the player picks, only their track there: then
  buildings, stations and facilities stay and only the track is paid for.

## Look

- Hexagons, not squares.
- Track runs in eight directions along four axes: across, along both diagonals, and straight up and
  down. On a hex it leaves through the middle of one of the six edges into the neighbour, or
  through the top or bottom corner, running along the edge between the two cells beside it into
  the cell beyond. A piece of track turns at most 60°. A station's track runs straight along one
  of the four axes. A station is built turned towards track that points into its cell, and while
  no track joins it, the first track laid to it turns it to come in straight, from its side too.
  Once track joins it, its way never changes and other track joins it only at its two ends: track
  laid against its side runs on round into one of them.
- Track is dark and distinct and readable at every zoom, and lies in the same perspective as
  everything else: running across the picture it shows narrower than running up it, its ballast
  bed a little above the ground. It is a model at the scale of the houses, lit by the same sun as the
  buildings: dark timber sleepers on grey-brown ballast of small stones, on a low bank that runs
  out into the ground beside it with no dark rim round it, and thin rails whose heads catch the
  light. Two tracks side by side lie 5 metres apart, so that two trains passing show both. Where
  tracks part, long timbers lie under both. From afar its sleepers are drawn two or four as one
  rather than melt into stripes. On hills and mountains it rises with the ground on
  a smoothed bed, with no spikes at bends, and runs out onto the plain at their foot with no
  step. A station there stands level, as high as its track runs out of it.
- Track climbs to a bridge on supports like the bridge's own, never on a bank of earth: on timber
  bents to a wooden one, arches to a stone one, masonry piers to a steel one and concrete piers to a
  concrete one, down to low walls at its foot. Trains cross a bridge inside it: its near railing,
  parapet or truss and the bars over the track stand before them. A bridge stands about 10 metres
  over its river, and a flyover 15 over the track it crosses, with room for wires or a guideway
  under it.
- Track that nothing joins ends inside its cell, at a station and in the open alike: its rails,
  sleepers and bank, rounded off with the ground strewn round it, stop short of any street along
  the cell's edge, with a buffer stop across every track. Once track joins that end, the stop goes and the track runs on to the edge. The stops are
  models of real ones at their size beside the rails: a box of old sleepers filled with gravel, at
  stations from level 3 up bent rails with buffers, and on a maglev guideway a steel frame of its
  own. None stands where trains cross over to a platform beside.
- A signal stands on the right of its own track, a little before the block it guards, so a train
  waits beside its own red light. It is a model of a real semaphore, as tall beside a station as a
  real one: a mast banded red and white under a crown, on a black lattice foot, lower than the
  smallest station and the truss of a steel bridge. Only its arm and its glasses, which could not be
  read at their true size, are drawn bigger. The arm rises as its light turns from red to green. It
  keeps its size beside everything round it at every zoom, and from far off only its lamp shows. On
  a maglev guideway signals are colour lights on slim posts.
- Of what is underground, only the entrances are drawn: tunnel portals, set into the rock, which
  rises right behind them. They are models of a real one, of the tunnel at Łupków, at their true
  size: pale ashlar round an arch between wing walls, two arches for quadruple track, and over it a
  hood of concrete for a maglev guideway. Track runs in level and straight and goes on into the dark,
  and trains grow dark with it. A portal on the far side of a mountain is seen from behind, as the
  top of its wall over the rock, and trains go in behind it. Track running straight across the
  picture has its portal turned a little to the viewer, so that its arch shows.
- The perspective is consistent, as in Railroad Tycoon 2: track lies under the trees and stations
  stand turned along their track. What stands before track, such as a skyscraper, hides it and the
  trains passing behind; nothing is drawn across its front. The art is our own.
- A building stands on the land it works with: a logging camp among trees.
- Buildings fill a cell's six sixths in a ring, each sixth facing one edge of the hex, and stay
  inside the sixths they take: neighbours in a cell never run into each other.
- Every building stands at one angle, whatever its size: its front, still towards the viewer,
  runs along the lower left and upper right edges of its hex, so the buildings of a town stand
  square to each other. Only what is laid out along the edges of its hex itself does not turn:
  ports, which face their water, farms, the Olympic stadium and the amusement park.
- A building taking half a cell lies on its upper or lower half. Only where track leaves it
  neither, or a minor river runs through less of it there, does it stand on the right or left
  half, turned to run up and down. Track keeps its way, and the rest of the cell fits round the
  big building.
- A building taking a sixth of a cell, a home too, stands a quarter of the way out from the
  cell's middle.
- Buildings stand off a minor river wherever their cell has room for them beside it: homes and
  works take the sixths it runs through last, a big building the half with less of it, and a
  farmstead moves along the back of its field to dry ground. The gardens it runs through are its
  banks, with reeds, a willow, an angler or a rowing boat.
- A town is made of whole hexagons, never loose triangles. A cell with anything that does not grow
  from the land (homes, works, shops, churches, ports) gets a road all round it, along every edge
  it shares with land, and its empty sixths are filled: gardens, parks, squares and markets by
  the people round it, gardens where too few cells round it are built up. Gardens lie on the
  land's own grass; only the richer parks are mown and the squares paved. Such cells side
  by side share a road along their common edge, and a loose piece of road joins the rest by the
  shortest way round the cells.
  Fields, farms, mines, quarries and logging camps keep their own ground and no road; a mine,
  pit or quarry standing in a town cell lies on the town's ground like the rest of it. Track and
  stations never lay a road.
- What fills the empty sixths of a town is laid out thing by thing, as on a layout: in gardens
  beds of vegetables, fruit trees, wells, beehives, washing and a pond inside a fence of their
  own, in parks walks, old trees and a bandstand, on squares cafes, kiosks and limes, and on
  markets stalls, each a model after a real one, with people of the age at work and at rest among
  them. Most of it is plain, so that what is striking stays rare: long grass under two trees, one
  crop from end to end, a cow at grass, a hedge and a bench, and on squares lawns, strips of grass
  and rows of trees rather than bare paving. In some cells a fence parts one garden from the next.
  It goes with the age as the roads do: hay carts and pigsties give way to garages, greenhouses,
  lawns with a paddling pool, playgrounds, car parks and bus stops. No cell has the same corner
  twice, cells beside each other differ, and a cell has one grand thing at most, such as a
  fountain, a market hall or a bandstand. Nothing there hides a building of its cell or turns its
  back to the viewer.
- The roads of a town are laid stone by stone, as sharp as its buildings: setts in courses across
  them between kerbs. Where a minor river runs under one, it crosses on a low stone bridge.
- Villages and towns are alive, and their roads tell where and when one is: who walks them, what
  drives along them and waits at their kerbs, and the lamps beside them go by how many people live
  round a road and by the age the world has come to. A shepherd, a hay cart and hens belong on a
  village's track, omnibuses, cabs and strollers in the middle of a town, and as the years go on
  crinolines give way to bustles, cloches and jeans, and carriages to the first motor cars, round
  saloons of the 1940s, hatchbacks and electric buses. Each is a model after a real one of its
  years, in many looks: nothing comes twice along one road, and alike things stand far apart. They
  are there to be looked at and change nothing in the game.
- Where track crosses the road of a town on the level, the road is closed as real ones of the age
  were: from about 1901 by white gates, from the 1930s by booms a keeper winds down and from the
  1970s by half barriers with lamps, a hut standing at about every other one. They always stay
  shut, and what comes along the road waits before them. Between the rails lie old sleepers, later
  slabs of concrete and then of rubber, level with the road. A dirt track has only the sleepers
  and, from the 1930s, a St Andrew's cross. Along a street track lies in the road as a tramway does,
  with nothing to close. Like everything on the roads they change nothing in the game.
- A forest is made of model trees, each standing on its own spot like a building and as sharp:
  broadleaved ones, spruces, palms in the jungle. Trees standing alone are the same ones. They are
  measured by the houses, as the trees of the parks are: a broadleaved tree stands as high as a
  house, a spruce a third higher. They stand close, crown to crown, with only a glade here and
  there.
- The edge of a forest wanders: it follows neither the sides of the hexes nor the foot of a
  mountain. Here woods climb right up to the rock, there they leave a wide meadow below it; up
  the slopes they are spruces, thinner and smaller towards the treeline.
- Hills are real hills, never light on flat ground, but low and gentle: each stands by itself with
  a rounded top of its own, the highest half as high again as a house, one side bright in the low
  sun and the other in shade. Their tops are bare, short pale turf, and bushes and small trees
  grow in the lush hollows between them; in the desert they are big dunes, and under woods they
  show in the trees. Towns, farms, track and rivers lie level in the valleys. The plain stays calm
  beside them.
- Open grassland is a wild meadow, as on a layout: short and long grass in softer and lusher
  patches over low rolling ground, drifts of flowers, and bushes of hawthorn, hazel and
  blackthorn, models like the trees, gathered in thickets. Above the trees mountains are bare rock
  in blocks with stones at its foot, and snow lies high up where the slope lets it.
- Orchards and plantations are planted with models of what they grow, in even rows inside their
  fence with their farmstead in view behind them: fruit trees, date palms, bananas, vines on their
  trellis, hops on their poles.
- Every crop is a model too, each its own plant, sown in rows up to the banks of any river through
  it, with no fence round it: at its edge it thins out into the meadow, with poppies, cornflowers
  and daisies, and two bushes stand by its farmstead. Wheat stands as tall as the people reaping
  it, maize and cane over their heads, potatoes in their ridges, rice in water. In some fields the harvest has begun, with people at
  work and what they brought in standing on the bare ground, such as sheaves of wheat in stooks.
- Animals stand on ground of their own, a model filling their fence: cattle on a flowering meadow
  with a pond, sheep on a hillside of short turf and stones, hens in a yard scratched bare, pigs
  in mud they rooted up.
- A farm is told by its farmstead as much as by its field: the buildings that crop needs, such as
  a red barn with a pair of silos for wheat, oast houses for hops or a windmill for cane, in
  colours that go with it, such as yellow for maize, blue for flax, amber and brown for hops and a
  purple roof for wine.
- Sugar looks like what it is made from: beet before a whitewashed farmhouse and a brick sugar
  house in mild lands, cane before a stone windmill and a planter's white house in hot ones.
- A desert is sand the wind heaped into dunes, lit along their crests and rippled across the wind,
  with gravel where they lie low and something on it here and there, as on a layout: bushes, dry
  grass, boulders, a lone acacia, and palms by the water. The jungle's floor is lush grass with
  ferns and broad leaves, deeper green where it is lusher, and patches of red earth.
- The savanna is golden grass in tall tussocks, greener where it is damper, with patches of red
  earth and the termites' mounds. The tundra is moss over low hummocks with heath, pale lichen,
  stones and the white heads of cotton grass, and the taiga's floor moss, needles, bilberry and
  reindeer lichen.
- The badlands are a dry steppe: straw-coloured tussocks, low grey sage, gravel and here and there a
  small pan of cracked clay, flat and calm, so track and buildings lie on it as on any land.
  Cold mountains rise from tundra, and mountains hide the rivers their slopes rise over.
- Every kind of building is recognisable at a glance from a middle zoom and never looks like a
  house or like another kind: it shows what it is by its shape and by one subtle sign, such as a
  gilt diamond on a jeweller's roof, never by a cottage with a sign on it.
- Every level of a building looks different, not only bigger: big and mega works have their own
  look, the same trade grown grander, and a mega one is spectacular.
- The game looks like a moving model railway, not pixel art; every new piece of art serves that
  look.
- The look to aim for is the first, 1984 seasons of the children's model-railway TV series about
  tank engines, filmed with real models on a layout: matte painted models with weathering, bright
  but soft daylight, brick and whitewashed stations, white picket fences, gravel ballast, rolling
  green hills, Victorian rolling stock in varnished teak, the 1850s most of all. Only the look of
  the models and the layout: never its characters, faces, names or liveries.
- One model at every zoom: it is drawn once at its largest and shrunk, never drawn again for each
  zoom, so the style never drifts.
- At every zoom above 3 the ground looks the same. The three furthest show the map as a board of
  hexagons with the buildings as badges on it, and hills and mountains standing where they stand
  closer up, the highest for all the rest. The two furthest are there to see where buildings are, so
  hills and mountains are small and faint on them. Land for sale lies in the shade as that board at
  every zoom.
- One scale for everything, measured by houses: buildings, trains, track, bridges, people, horses
  and motor cars all stand at their true size beside one another. A barn is a touch bigger than a
  house, a works bigger than a tenement, a station fits the buildings around it, a person reaches
  its door's lintel and an engine of 1850 hides no platform. No engine, age or kind of thing has a
  scale of its own. Coaches and the longest engines are a little shortened along, as on a layout.
  Only farm animals are drawn bigger, twice their size, and what stands in gardens and on squares
  for people to use, half as big again.
- A building's colours follow what it makes and its tier: red copper for beer, white and
  blue for milk, glowing metal and steel grey for steel, each touched with the colour of its tier,
  the tier of what it makes. Homes show theirs in their roofs: grey and green houses, blue
  tenements, purple blocks of flats and gold skyscrapers.
- Every building stands on the ground and inside its cell: nothing floats or sticks out of its hex.
- Trains, trees and buildings are realistic, like 3D models on a layout, never toys, with as much
  detail as can be drawn.
- Trains stand on their track with a soft shade under them and no line round them, as the buildings
  do. Only from afar, where a small dark train would be lost on its track, a thin line parts it from
  that.
- A station looks its level and matches the other buildings. Each level has several looks, each
  after a real station.
- Signs, boards and liveries carry real words in Latin letters, never strokes that only look like
  writing.
- Rarity has the same colours everywhere: green common, blue rare, purple epic, gold legendary.
- What the map marks, such as a station's reach or how satisfied buildings are, is a light wash
  that what stands there shows through, glowing towards a thin line along its border; cells
  marked alike run together with no lines between them.
- A building that came up near a station glows in the colour of its rarity for a year, fading over
  the last three months, or until the card that told of it is taken away: a light round its shape
  that hides neither it nor anything before it, and zoomed out to the board a ring round its badge.
- A building the player right-clicks shows what it traded last month as see-through lines low over
  the ground: red from every place that brought it anything it needs or takes as a bonus, green to
  every place that took what it made, other buildings and the player's stations alike; what came by
  train comes from the station that handed it out. What a works still had in stock counts as
  brought too, the oldest used up first, so its line stays while it lives off that stock. Glints run
  along each line the way the goods went, and their icons lie on it.
- Art is judged by eye first: a change to the art alone is shown in the game and the tests run
  only once its look is approved.

## Windows

- Every window always shows its title and an X to close it at its top. Both stay put: what the
  window holds scrolls under them and nothing covers them. Only the tutorial has no X: it stays until it
  is over.
- A window's main button, such as Buy, is always in view and never scrolls away.
- Buying opens its own screen with the stats and a big picture of each choice, and what was bought
  is set up on that same screen.
- Something newly bought does not start until the player has finished setting it up.
- The default is the safer, less blocking choice: waiting for a full load is off.
- Choosing a cargo shows only what the station has, without scrolling, and what the next stop
  needs.
- A window shows no numbers that tell the player nothing at that moment.
- The bar along the top holds what is looked at all the time: the date and the speeds at its left,
  the company's money, larger than anything else, on a board in its middle, and at its right the
  buttons opening windows, with their names where there is room. What works the map stands at the
  minimap, and what is wanted only now and then in one menu in the corner.
- A pause always shows, readably, at the top in the middle of the screen.
- The game says why something stands still: a train waiting for a way says so.
- Windows are furniture of the layout's control room, in one palette: fluted walnut (#4E3324)
  for frames, headers and the top bar; beryllium bronze (#A98057) for the rims of windows and
  buttons, level lamps and arrows; gunmetal (#2D2F32) for icons, the close cross and small round
  buttons; cream (#EFE6DA) inside windows and on buttons, over a faint marble (#ECE7E0); beige
  (#E2D4C1) for chips, icon pads and bars' tracks. Text is ink (#26231F) on cream, greyish brown
  (#8A7562) for what matters less and bone (#F4EADC) on wood. Cherry (#A63D2C) marks a loss or a
  warning and olive (#5F7F45) a gain, sparingly. Every other colour means something in the game,
  such as rarity, a town or a station's reach, and keeps it.
- Every text is set in Bitter, a slab serif like an old timetable's print, regular or bold, with
  every digit as wide as the others so numbers line up in columns.
- Every window is built from the same ready pieces: its frame and title, buttons, bars, help
  marks, side drawers and dialogs, so windows look alike and a change to a piece changes them all.
- What a window can open beside it, such as a station's facilities, slides out of its side as a
  drawer, level with its top, like the next page of a book.
- A figure that needs explaining gets a (?) beside it that explains it on hover.
- The notice of a month in which something was built near a station shows a picture of the building
  as it stands on the map, framed in the colour of its rarity, its name and the station's; the
  window it opens frames its pictures alike.
- The map beside a schedule is a railway map printed on paper, as of old: pale woods of little
  trees, hills and mountains softly shaded, rivers, towns as the blocks of their houses, land not
  bought yet fainter. Track is a thin ticked line and where the schedule runs a broad bronze one,
  its stops numbered; it shows all of where the schedule runs, or every station while it has no
  stops. Names on it never run into each other, a station or the track. The small map in the corner
  and the world map beside it are printed on the same paper: the land drawn finer, track a plain
  thin line, stations rings, and what the view shows framed, with the rest a little shaded.
