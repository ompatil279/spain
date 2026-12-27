#pragma once
#include <cmath>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <utility>

namespace UrbanX {
struct Local { double east, north, up; };
struct Engine { double x, y, z; };
constexpr Engine toEngine(Local p) { return {100*p.north, 100*p.east, 100*p.up}; }
constexpr Local fromEngine(Engine p) { return {p.y/100, p.x/100, p.z/100}; }

// Streaming selection is derived from the player, never a route index.
inline std::pair<int,int> cell(Local p, double sizeMetres) {
    if (!std::isfinite(sizeMetres) || sizeMetres <= 0)
        throw std::invalid_argument("invalid cell size");
    auto index = [sizeMetres](double value) {
        double i = std::floor(value / sizeMetres);
        if (!(i >= std::numeric_limits<int>::min() && i <= std::numeric_limits<int>::max()))
            throw std::out_of_range("invalid cell index");
        return static_cast<int>(i);
    };
    return {index(p.east), index(p.north)};
}

// One owner advances integer microseconds. Rendering only reads tick and blend.
class Clock {
    using Count = std::int64_t;
    Count step_, elapsed_ = 0;
    bool paused_ = false;
public:
    explicit Clock(Count stepUs): step_(stepUs) {
        if (step_ <= 0) throw std::invalid_argument("invalid step");
    }
    Count tick() const { return elapsed_/step_; }
    double blend() const { return double(elapsed_%step_)/step_; }
    void pause(bool value) { paused_ = value; }
    void advance(Count deltaUs) {
        if (deltaUs < 0 || deltaUs > std::numeric_limits<Count>::max()-elapsed_)
            throw std::out_of_range("invalid delta");
        if (!paused_) elapsed_ += deltaUs;
    }
    void seek(Count tick) {
        if (tick < 0 || tick > std::numeric_limits<Count>::max()/step_)
            throw std::out_of_range("invalid tick");
        elapsed_ = tick*step_;
    }
};
}
