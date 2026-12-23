// Work done a part at a time, so that a long piece of it stalls no frame (railroads.sim.steps): a coroutine
// that stops for a moment with `co_yield 0` and ends with `co_return` what it came to.
#pragma once

#include <coroutine>
#include <exception>
#include <optional>
#include <utility>

namespace rail {

template <class T>
class Steps {
public:
    struct promise_type {
        std::optional<T> value;
        std::exception_ptr wrong;

        Steps get_return_object() { return Steps(std::coroutine_handle<promise_type>::from_promise(*this)); }
        std::suspend_always initial_suspend() noexcept { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        std::suspend_always yield_value(int) noexcept { return {}; }
        void return_value(T one) { value = std::move(one); }
        void unhandled_exception() { wrong = std::current_exception(); }
    };

    explicit Steps(std::coroutine_handle<promise_type> work) : work_(work) {}
    Steps(Steps&& other) noexcept : work_(std::exchange(other.work_, nullptr)) {}
    Steps& operator=(Steps&& other) noexcept {
        std::swap(work_, other.work_);
        return *this;
    }
    ~Steps() {
        if (work_) work_.destroy();
    }

    // Goes on to the next stop; whether there is more to do.
    bool step() {
        if (!work_.done()) work_.resume();
        if (work_.promise().wrong) std::rethrow_exception(work_.promise().wrong);
        return !work_.done();
    }
    // Does all that is left and gives what it came to.
    T finish() {
        while (step()) {}
        return std::move(*work_.promise().value);
    }

private:
    std::coroutine_handle<promise_type> work_;
};

}  // namespace rail
