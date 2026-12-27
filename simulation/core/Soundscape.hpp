#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace UrbanX {
constexpr int AudioHz=16000;
constexpr int LoopSamples=22*AudioHz;

// Gain and delay controls are synthetic review values.
struct Listener {
    double cafeMetres=12, roof=0, wet=0, wind=0, occupancy=.6;
    double vehicleMetres=1000, vehicleSpeed=0, radialSpeed=0, bearing=0;
    bool occluded=false, paving=true;
};

inline double noise(std::uint32_t seed) {
    seed^=seed>>16; seed*=0x7feb352dU; seed^=seed>>15; seed*=0x846ca68bU; seed^=seed>>16;
    return double(seed)/2147483648.-1;
}

struct Mix {
    double bed, motion;
    double total() const {return bed+motion;}
};

class Soundscape {
    std::vector<std::int16_t> samples;
    double phase=0, indoor=0, filter=0, smooth=0, shoe=0;
    std::int64_t cursor=0, lastStep=-100000;
    std::uint32_t foot=0;
public:
    bool load(const std::vector<std::int16_t>& source) {
        if (source.size()!=LoopSamples) return false;
        samples=source;
        return true;
    }
    void seek(std::int64_t sample) {
        cursor=std::max<std::int64_t>(0,sample);
        lastStep=-100000;
        phase=filter=indoor=smooth=shoe=0;
        foot=0;
    }
    void step() {lastStep=cursor; ++foot;}
    Mix next(const Listener& ctx) {
        constexpr double tau=6.283185307179586;
        if (samples.empty()) return {};
        const auto idx=static_cast<std::uint32_t>(cursor);
        const double t=double(cursor)/AudioHz;
        indoor+=(ctx.roof-indoor)*.0005;
        double ambient=samples[cursor%LoopSamples]/32768.;
        filter+=(ambient-filter)*.18;
        ambient=ambient*(1-indoor)+filter*.34*indoor;
        const double breeze=noise(idx)*(.002+.0012*ctx.wind);
        const double drops=ctx.wet*(.015+.025*indoor)*noise(idx+8771);
        const double machine=ctx.occupancy*(.014*std::sin(tau*98*t)+.022*noise(idx+513))
            *std::pow(.5+.5*std::cos(tau*t/9.3),6)/(1+.25*ctx.cafeMetres);
        double movement=0;
        const double age=double(cursor-lastStep)/AudioHz;
        if (age>=0 && age<.31) {
            const double hz=(ctx.paving?122.:83.)+(foot%3)*6;
            shoe+=(noise(idx+foot*13)-shoe)*.24;
            const double hit=std::sin(tau*age*hz)*.058+.095*shoe;
            movement=hit*std::exp(-age*31)*std::min(1.,age*220);
            if (age>.063) movement+=.023*shoe*std::exp(-45*(age-.063));
            if (age>.116) movement+=.009*noise(idx-1856)*std::exp(-31*(age-.116));
        }
        const double pitch=343./(343.+std::clamp(ctx.radialSpeed,-45.,45.));
        phase=std::fmod(phase+tau*(49+ctx.vehicleSpeed*4)*pitch/AudioHz,tau);
        const double motor=(std::sin(phase)+.25*std::sin(phase*2)+noise(idx)*.12)*.09/
            (1+.15*ctx.vehicleMetres)*(ctx.occluded?.23:1.);
        smooth+=(motor-smooth)*.07;
        ++cursor;
        return {ambient+(1-.72*indoor)*breeze+drops+machine,movement+smooth};
    }
};
}
