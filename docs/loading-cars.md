# How cars load

What a car takes on at a station and how long its train waits. The rules live in
`src/railroads/sim/calls.py` (`pick_load`, `load`, `waited_for`, `loaded`), and the player reads them
in `src/railroads/ui/loading_guide.py`: under the (?) over a schedule's stops and on the Loading cars
tab of the help. Change all three together.

## Kinds of cars

- A car of **one good** carries that good alone.
- A car of **several goods**, from era 2, takes up to three goods of any kinds dropped on it. It
  carries one of them at a time, never two together. Passengers and mail ride only in cars of their
  own, and processed food (`MIXED_CAR_MOST` in `sim/trains.py`) fills such a car with less than one
  of its own: 13 bread instead of 89 in a car of generation 2.

## Lock open

The car loads at once whatever is there and the train does not wait for it. A car of several goods
takes the one that pays most at the next stop for what it can load now, full or not.

## Lock shut

The train waits for the car.

- **One good**: it loads as the good comes in, until it is full.
- **Several goods**: it stays empty until the station holds enough of one of them to fill it. Nothing
  is set aside meanwhile: other trains and the buildings around may still take it. The car shows the
  good nearest to filling it and how much of it there is.
- **Enough of more than one** to fill it, in this order:
  1. a good the station is full of,
  2. a good the station is at least 70% full of (`NEARLY_FULL`),
  3. any other.

  Between goods on the same step, the one a full car of which pays most at the next stop.

## The train

- Cars choose one by one from the front, each on its own: two may take the same good even where the
  next stop pays for one load only.
- Cars weigh what they really load. Each takes only a good its engine can pull it full of on top of
  the cars in front (`StationCalls.rooms`); one the train still waits to fill counts as the heaviest
  of its goods that fits. With 30 t to pull, two cars of 13 t leave too little for a third, two of
  10 t leave room for one of up to 10 t.
- A car none of whose goods is light enough stays at the station and is not waited for. A train of
  cars for one good each is given only as many as its engine pulls full, so nothing changes there.
- It leaves once every locked car is full or the engine pulls no more.
- It can load what the station gathered, what is reserved for the player's trains, and what trains
  brought that the buildings around have no use for this month.
- Passengers and mail board only for a stop in another town.
- Where nothing the car could take pays at the next stop, it takes what it can load the most of.
