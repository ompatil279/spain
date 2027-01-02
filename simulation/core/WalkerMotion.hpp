#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace UrbanX {
// Angular offsets in radians. Sample from simulation time, never wall time.
struct WalkerMotion {
    double yaw=0,pitch=0,lean=0,relax=0;

    static WalkerMotion sample(int id,std::int64_t tick,double blend,double walking) {
        if (tick<0 || !(blend>=0 && blend<1) || !std::isfinite(walking)) return {};
        constexpr double tau=6.283185307179586;
        const double idle=1.-std::clamp(walking,0.,1.);
        const auto phase=[&](int period,int offset) {
            return tau*((tick%period)+blend)/period + id*double(offset)*.01;
        };
        // Smoothly glance, hold briefly, then look ahead. Each actor has
        // different glance and breathing periods, independent of mesh choice.
        const double cycle=phase(158+7*(id%5),217);
        const double glance=std::tanh(2.2*std::sin(cycle));
        const double breath=std::sin(phase(79+3*(id%4),135));
        const double hand=std::sin(phase(107+4*(id%3),163));
        return {(.085+.255*idle)*glance,
                (.018+.04*idle)*std::sin(phase(113+id%9,97)),
                idle*(.015+.014*breath),idle*(.045*hand+.02*breath)};
    }
};
}
