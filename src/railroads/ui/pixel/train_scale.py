"""How big trains are drawn on the map: at their true size beside the houses and stations
(railroads.ui.pixel.art.lit_scene.CELL_METRES). Their models are built in model cells, u along the
track, v across it and z up from the rails, each MODEL_METRES metres long, which makes it SCALE
cells on the map. The engine, tender and cars of a train sit COUPLING model cells apart; how long
each of them is on the map is the simulation's (railroads.sim.trains), which the models follow."""

from railroads.ui.pixel.art.lit_scene import CELL_METRES

MODEL_METRES = 14.4
SCALE = MODEL_METRES / CELL_METRES
COUPLING = 0.04
