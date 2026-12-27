#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <optional>
#include <vector>

namespace UrbanX {
struct SolarDirection {double azimuth, altitude;};

// NOAA fractional-year approximation. UTC, geometric centre, no refraction.
// Output azimuth measured clockwise from UTM 31 grid north at the Girona origin.
inline std::optional<SolarDirection> sun(int day, bool leap, double utcHour) {
    const int days = leap ? 366 : 365;
    if (day<1 || day>days || !(utcHour>=0 && utcHour<24)) return std::nullopt;
    constexpr double rad = 3.141592653589793/180;
    constexpr double lat = 41.3949996*rad, lon=2.1709084, convergence=-.54825561433;
    const double f=360*rad/days*(day-1+(utcHour-12)/24);
    const double equation=229.18*(.000075+.001868*std::cos(f)-.032077*std::sin(f)
                                  -.014615*std::cos(2*f)-.040849*std::sin(2*f));
    const double dec=.006918-.399912*std::cos(f)+.070257*std::sin(f)
        -.006758*std::cos(2*f)+.000907*std::sin(2*f)
        -.002697*std::cos(3*f)+.00148*std::sin(3*f);
    const double hour=(utcHour*15+equation/4+lon-180)*rad;
    const double east=-std::cos(dec)*std::sin(hour);
    const double north=std::cos(lat)*std::sin(dec)-std::sin(lat)*std::cos(dec)*std::cos(hour);
    const double up=std::sin(lat)*std::sin(dec)+std::cos(lat)*std::cos(dec)*std::cos(hour);
    return SolarDirection{std::fmod(std::atan2(east,north)/rad-convergence+360.,360.),
                          std::atan2(up,std::hypot(east,north))/rad};
}

struct Weather { double cloud, wind, rain, wet; };
inline constexpr std::array<Weather,5> Presets{{
    {.04,1.6,0,0},{.45,3.2,0,0},{.9,4.2,0,0},{.94,4.8,2,.46},{1,9,18,.97}
}};

// Analytic response to commands, sampled by absolute simulation tick.
// Rewinding and editing discards the superseded future.
class WeatherTrack {
    struct Event { std::int64_t tick; Weather from, to; };
    std::vector<Event> events;
    Weather initial;
public:
    explicit WeatherTrack(unsigned preset=0): initial(Presets[preset<5 ? preset:0]) {}
    Weather sample(std::int64_t tick) const {
        auto it=std::upper_bound(events.begin(),events.end(),tick,
            [](std::int64_t when,const Event& event){return when<event.tick;});
        if (it==events.begin()) return initial;
        --it;
        double seconds=(tick-it->tick)*.05;
        double t=std::min(1.,seconds/12.);
        double a=t*t*(3-2*t);
        auto mix=[a](double x,double y){return x+(y-x)*a;};
        double tau=it->to.wet>it->from.wet ? 35. : 460.;
        return {mix(it->from.cloud,it->to.cloud),mix(it->from.wind,it->to.wind),
            mix(it->from.rain,it->to.rain),
            it->to.wet+(it->from.wet-it->to.wet)*std::exp(-seconds/tau)};
    }
    bool change(std::int64_t tick,unsigned preset) {
        if (tick<0 || preset>=Presets.size()) return false;
        auto at=sample(tick);
        auto it=std::lower_bound(events.begin(),events.end(),tick,
            [](const Event& e,std::int64_t t){return e.tick<t;});
        if (it-events.begin()>=4096) return false;
        events.erase(it,events.end());
        events.push_back({tick,at,Presets[preset]});
        return true;
    }
};
}
