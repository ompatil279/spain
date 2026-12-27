#pragma once
#include "World.hpp"
#include "City.hpp"

namespace UrbanX {
class SimulationClock {
    Clock clock = *Clock::create(StepUs);
    double remainderUs = 0;
    bool frozen = false;
public:
    std::int64_t tick() const { return clock.tick(); }
    bool paused() const { return frozen; }
    void toggle() {
        frozen = !frozen;
        clock.pause(frozen);
    }
    bool update(double seconds) {
        if (!std::isfinite(seconds) || seconds < 0) return false;
        if (frozen) return true;
        const double total = remainderUs + seconds*1000000.0;
        if (total >= double(std::numeric_limits<std::int64_t>::max())) return false;
        const auto us = static_cast<std::int64_t>(total);
        if (!clock.advance(us)) return false;
        remainderUs = total-us;
        return true;
    }
    bool step() {
        if (!frozen || !clock.seek(tick()+1)) return false;
        remainderUs = 0;
        return true;
    }
    void reset() { *this = SimulationClock{}; }
};
}
