#pragma once

namespace rail {

// Amounts closer together than this count as the same: what is left of a sum that should come to
// nothing, or to all of something.
constexpr double EPSILON = 1e-9;

}  // namespace rail
