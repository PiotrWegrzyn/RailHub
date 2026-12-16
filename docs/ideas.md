# Ideas for later

Ideas the player raised that are not built or agreed yet.

## Land past the place's map

Buying lots next to the map is built (README, Maps), but only as far as the map of the game's
place reaches: a lot with no land on it is never offered. The player asked for no limit at all,
which needs lots past the place's map made from the world's map data, the way a random place's
map is (`railroads.mapgen.world_files`).

## A goods market

A market window listing the price of every good in the world and how it changes over time, as
the fuel market already does for coal, wood and diesel: prices pulled up by demand and down by
supply. Freight would pay a share of these market prices, and the player's own goods would sell
at them. Raised on 2026-11-18.

## A balanced test map

One map made for balancing, a cross-section of the world: four quarters split by rivers, each a
different land (green and temperate, desert, tundra, savanna), each with a fair share of streams,
rivers, hills, mountains, sea and lakes. Growth and the economy would be tuned on it once the
tuning on Poland is done. Raised on 2026-11-21.

## Spare supply draws its users

Where much of a good is made and nobody nearby uses it, the works that would use it come up more
likely: lots of coal and no steel mill makes a steel mill likelier, many cattle make a dairy
likelier. Raised on 2026-11-21.

## Land on other continents through a sea port

For the next version of the game. Once the player has a port by the sea, they can buy lots on
other continents, in nine places: Japan, Africa, three places in the USA, Russia, the UK and
Australia. Raised on 2026-11-26.

## Ships sailing between ports

Ships that carry goods between the player's ports (railroads.sim.ports) sail on the map along the
water between them, instead of the goods only arriving each month: sailing ships first, then
steamers, then motor ships and container ships as the eras change. Raised on 2026-11-26.

## Companies and corporations

For the future. Owning several works of one kind lets the player join them into a business: with
three butchers bought, the player founds a company that raises what those three make. With ten
of a kind, the company becomes a corporation, which can put up new works of that kind for a large
sum. Raised on 2026-11-27.

## Traffic on town roads

Cars driving on the roads round town cells, moved by the Nagel–Schreckenberg cellular automaton:
the road is cut into car-length cells, and every second each car speeds up by one, slows to the
free cells ahead of it, now and then slows by one for no reason, and moves on by its speed. Busy
towns then get jams that come from nowhere and travel backwards, as on real roads. Only for the
look of the layout, the cars carry nothing. Not for trains: block signals already keep them apart,
and a train braking for no reason could not be explained to the player. Raised on 2026-12-05.

## Moving block signalling

A late-era technology for signals. Today track is cut into fixed blocks and a block holds one
train, so a train waits until the one ahead has left the whole block. With moving blocks, as in
modern metros and ETCS level 3, a train follows the one ahead at its own braking distance instead,
wherever that ends, so the same line carries more trains. It would come with an era, as
technology takes micromanagement off the player over time, and a train waiting would still say
which train it waits for. Raised on 2026-12-05.

## Fuel from the player's own stations

Trains once took coal, logs or diesel fuel out of the stockpile of the station they set off from,
cheaper than at retail, and electricity from the player's own power plants at a fifth of the
price, on a fuel market whose prices moved with demand against supply. Taken out in 0.5.586 for a
set running cost a cell for every engine, as the game was complicated enough. It could come back
as a discount on that running cost for a train setting off from a station that holds its fuel.
Raised on 2026-12-10.

## Stations that keep the look of their era

A station goes up in the look of the era it is built in and keeps it until the end of the game or
until it is raised a level, which builds it anew in the look of that day's era. So a wooden depot
of the 1850s still stands by the line in 2000 if nobody ever raised it. Raised on 2026-12-11.

## Workers and travellers

People split into two kinds, workers and travellers, instead of passengers all alike. Raised on
2026-12-14, worked out on 2026-12-15:

- Passengers as they are now go.
- Every home sends out 2 people looking for work a month.
- Every works needs them in its recipe: without them it makes nothing. Once it has made its goods
  it sends the same people back home, and every home takes as many back a month as it sent, 2.
- People walk to work and home within 10 cells; they get no further on foot.
- Those who find no work go to a station and become passengers. If no train takes them, they are
  gone after a month.
- Those a train takes to another town become workers there for a month and are handed out to its
  works.

## Work and wealth

Two new things homes want, raised on 2026-12-15:

- Work: every home needs it, weighed about as heavily as heating. Everything that is not a home, a
  church or a maker of entertainment makes some: farms and bakeries a little, factories and the
  like a lot. It counts a little towards a building's weight in the balance, but not towards what
  it makes: it adds nothing to its worth or the price of its shares. How much each makes and needs
  is not decided yet.
- Wealth: a bonus homes take. The mint would make it for now; later offices, a bank and more
  buildings like them would too.

## More at the turn of the year

The end of a year gets more than the choice of cards: a summary of the year and its reports, and
last of all, once the cards are picked, what buildings they drew. What the summary holds is not
decided yet. Raised on 2026-12-14.
