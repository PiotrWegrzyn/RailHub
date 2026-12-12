# How cars load

What a car takes on at a station and how long its train waits. The rules live in
`src/railroads/sim/calls.py` (`pick_load`, `load`, `waited_for`, `loaded`), and the player reads them
in `src/railroads/ui/loading_guide.py`: under the (?) over a schedule's stops and on the Loading cars
tab of the help. Change all three together.

## Kinds of cars

- A car of **one good** carries that good alone.
- A car of **several goods**, from era 2, takes up to three goods of any kinds dropped on it. It
  carries one of them at a time, never two together.
- A **general** car, from era 3, takes any food or any common goods, one at a time.

## Lock open

The car loads at once whatever is there and the train does not wait for it. A car of several goods and
a general one take the good that pays most at the next stop for what they can load now, full or not.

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
- **General**: it too waits for enough of one good, and takes the best paid of those.

## The train

- Cars choose one by one from the front, each on its own: two may take the same good even where the
  next stop pays for one load only.
- It leaves once every locked car is full or the engine pulls no more.
- It can load what the station gathered, what is reserved for the player's trains, and what trains
  brought that the buildings around have no use for this month.
- Passengers and mail board only for a stop in another town.
- Where nothing the car could take pays at the next stop, it takes what it can load the most of.
