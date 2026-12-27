#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <optional>
#include <utility>

namespace UrbanX {
struct Local { double east, north, up; };
struct Engine { double x, y, z; };
constexpr Engine toEngine(Local p) { return {100*p.north, 100*p.east, 100*p.up}; }
constexpr Local fromEngine(Engine p) { return {p.y/100, p.x/100, p.z/100}; }

// Convert input to a bounded movement request. Only the collision controller
// can commit the resulting position. A route or replay never owns this input.
inline std::optional<Local> movement(double headingDeg, double forward, double right) {
    if (!std::isfinite(headingDeg) || !(std::abs(forward)<=1 && std::abs(right)<=1))
        return std::nullopt;
    const double yaw = std::remainder(headingDeg,360.0)*0.017453292519943295;
    const double scale = 1.0/std::max(1.0,std::hypot(forward,right));
    return Local{scale*(forward*std::sin(yaw)+right*std::cos(yaw)),
                 scale*(forward*std::cos(yaw)-right*std::sin(yaw)),0};
}

using Cell = std::pair<int,int>;
inline std::optional<Cell> cell(Local p, double sizeMetres) {
    if (!std::isfinite(sizeMetres) || sizeMetres <= 0) return std::nullopt;
    const double x = std::floor(p.east/sizeMetres);
    const double y = std::floor(p.north/sizeMetres);
    auto fits = [](double i) {
        return i >= std::numeric_limits<int>::min() && i <= std::numeric_limits<int>::max();
    };
    if (!fits(x) || !fits(y)) return std::nullopt;
    return Cell{static_cast<int>(x),static_cast<int>(y)};
}

// One owner advances integer microseconds. Rendering only reads tick and blend.
class Clock {
    using Count = std::int64_t;
    Count step_, elapsed_ = 0;
    bool paused_ = false;
    explicit Clock(Count stepUs): step_(stepUs) {}
public:
    static std::optional<Clock> create(Count stepUs) {
        if (stepUs <= 0) return std::nullopt;
        return Clock(stepUs);
    }
    Count tick() const { return elapsed_/step_; }
    double blend() const { return double(elapsed_%step_)/step_; }
    void pause(bool value) { paused_ = value; }
    [[nodiscard]] bool advance(Count deltaUs) {
        if (deltaUs < 0 || deltaUs > std::numeric_limits<Count>::max()-elapsed_) return false;
        if (!paused_) elapsed_ += deltaUs;
        return true;
    }
    [[nodiscard]] bool seek(Count tick) {
        if (tick < 0 || tick > std::numeric_limits<Count>::max()/step_) return false;
        elapsed_ = tick*step_;
        return true;
    }
};
}
