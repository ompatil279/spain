#pragma once
#include "World.hpp"
#include "City.hpp"

namespace UrbanX {
class SimulationClock {
    Clock clock = *Clock::create(StepUs);
    double remainderUs = 0;
    double rate = 1;
    bool frozen = false;
public:
    std::int64_t tick() const { return clock.tick(); }
    bool paused() const { return frozen; }
    double blend() const { return clock.blend(); }
    double speed() const { return rate; }
    bool setSpeed(double value) {
        if (!(value>=.25 && value<=4)) return false;
        rate = value;
        return true;
    }
    bool seek(std::int64_t value) {
        if (!clock.seek(value)) return false;
        remainderUs=0;
        return true;
    }
    void toggle() {
        frozen = !frozen;
        clock.pause(frozen);
    }
    bool update(double seconds) {
        if (!std::isfinite(seconds) || seconds < 0) return false;
        if (frozen) return true;
        const double total = remainderUs + seconds*rate*1000000.0;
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
