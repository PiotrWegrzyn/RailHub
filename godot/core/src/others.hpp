#pragma once

namespace rail {

// Answers what other programs ask this one about its window. Godot lets macOS do so once a frame only, and a
// program that arranges windows asks a dozen things in a row at every press of the mouse, holding the press
// until it knows: half a second. Whoever is asking is answered to the end here, within 4 ms.
void answer_others();

}  // namespace rail
