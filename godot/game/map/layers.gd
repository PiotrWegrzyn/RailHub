class_name MapLayers
extends RefCounted
## What of the map shows from how near: each thing is on one layer, and the camera sees only those that
## its zoom calls for.

const ALWAYS := 1
const BODIES := 2
## Models of which there are pictures, and those pictures for when they are small.
const MODELS := 1024
const PICTURES := 2048
## The same of what stands in streets, too small to show from as far.
const CROWD := 4096
## Fences and the like, whose bars are thinner than a pixel until one is very near: their pictures and their models.
const THIN := 8192
const THIN_MODELS := 16384
const FINE := 4
const PLANTS := 8
const DOTS := 16
const TRACK_BAND := 32
const TRACK_BARS := 64
const TRACK_SOLID := 128
const TRACK_SMALL := 256
const TRACK_BED := 512

## From how many pixels a metre each shows, and up to how many.
const FROM := {
	BODIES: 0.30, PICTURES: 0.30, CROWD: MapStreets.THINGS_FROM, THIN: MapStreets.THINGS_FROM, MODELS: MapPictures.UP_TO, THIN_MODELS: MapCrowd.THIN_TO, FINE: 9.0, PLANTS: 1.5, TRACK_BED: 1.2, TRACK_BARS: 1.2, TRACK_SOLID: 32.0, TRACK_SMALL: 40.0,
}
const TO := {DOTS: 0.30, PICTURES: MapPictures.UP_TO, CROWD: MapPictures.UP_TO, THIN: MapCrowd.THIN_TO, TRACK_BAND: 1.2, TRACK_BARS: 32.0}


static func seen_at(dots: float) -> int:
	var found := ALWAYS
	for one: int in [BODIES, MODELS, PICTURES, CROWD, THIN, THIN_MODELS, FINE, PLANTS, DOTS, TRACK_BAND, TRACK_BARS, TRACK_SOLID, TRACK_SMALL, TRACK_BED]:
		if dots >= FROM.get(one, 0.0) and dots < TO.get(one, INF):
			found |= one
	return found
