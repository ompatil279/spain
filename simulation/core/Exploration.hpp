#pragma once
#include <cmath>
#include <cstdint>

namespace UrbanX {
enum class View : std::uint8_t {
    Walk, Chase, Drive, Drone, Sequence, Satellite, Planner, Traffic, Person, Photo, Count
};
struct Access {
    bool tracing=false, target=false, sequence=false;
    bool live=false, reserved=false, parked=false, clearExit=false, released=false;
};
inline bool walking(View v) { return v==View::Walk || v==View::Chase; }
inline bool overhead(View v) { return v==View::Satellite || v==View::Planner; }
inline bool follows(View v) { return v==View::Traffic || v==View::Person; }
inline bool allowed(View from, View to, const Access& a) {
    if (from>=View::Count || to>=View::Count) return false;
    if (from==to) return true;
    if (a.tracing) return false;
    if (from==View::Drive && !(a.parked && a.clearExit && a.released)) return false;
    if (to==View::Drive) return a.live && a.reserved && a.parked;
    if (to==View::Sequence) return a.sequence;
    return !follows(to) || a.target;
}
inline double stick(double raw) {
    if (!std::isfinite(raw) || std::abs(raw)<=.15) return 0;
    if (std::abs(raw)>=1.) return std::copysign(1.,raw);
    return std::copysign((std::abs(raw)-.15)/.85,raw);
}
// Local UE centimetres, scoped to the 6 x 6 pilot.
struct Shot {
    double north, east, up, pitch, yaw, fov;
    bool valid() const {
        return std::abs(north)<=19100 && std::abs(east)<=19100 && up>=-500 && up<=20000
            && std::abs(pitch)<=90 && std::abs(yaw)<=180 && fov>=35 && fov<=110;
    }
};
}
