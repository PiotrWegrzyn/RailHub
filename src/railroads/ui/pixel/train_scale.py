"""How big trains are drawn on the map. Their models are built in model cells, u along the track,
v across it and z up from the rails, and each model cell is SCALE cells on the map, so trains sit
on the narrow track. The engine, tender and cars of a train sit COUPLING model cells apart; how long
each of them is on the map is the simulation's (railroads.sim.trains), which the models follow."""

SCALE = 0.27
COUPLING = 0.04
