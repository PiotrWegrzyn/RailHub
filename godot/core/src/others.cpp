#include "others.hpp"

#ifdef __APPLE__

#include <CoreFoundation/CoreFoundation.h>

namespace {
constexpr double LONGEST = 0.004;
// How long the next question may take to come, in seconds.
constexpr double NEXT = 0.0007;
}  // namespace

void rail::answer_others() {
    const double until = CFAbsoluteTimeGetCurrent() + LONGEST;
    auto did = CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.0, true);
    while (did == kCFRunLoopRunHandledSource && CFAbsoluteTimeGetCurrent() < until)
        did = CFRunLoopRunInMode(kCFRunLoopDefaultMode, NEXT, true);
}

#else

void rail::answer_others() {}

#endif
