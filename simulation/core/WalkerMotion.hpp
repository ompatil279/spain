#pragma once
#include "WalkerAttention.hpp"
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace UrbanX {
// Angular offsets in radians. Sample from simulation time, never wall time.
struct WalkerMotion {
    double yaw=0,pitch=0,lean=0,relax=0;

    double blink=0,brow=0,smile=0;
    double gesture=0; // Signed by side, positive for the right hand.

    static double closure(int id,std::int64_t tick,double blend) {
        // 100 ms closing, 50 ms closed, 150 ms reopening at 20 Hz.
        const int period=76+7*(id%6);
        const int offset=16+19*(id%4);
        const double t=(tick%period+period-offset)%period+blend;
        const double u=std::clamp(std::min(t*.5,(6.-t)/3.),0.,1.);
        return u*u*(3.-2.*u);
    }

    static WalkerMotion sample(int id,std::int64_t tick,double blend,double walking,
                               WalkerAttention attention={}) {
        if (id<0 || tick<0 || !(blend>=0 && blend<1) || !std::isfinite(walking)) return {};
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
        const double yaw=attention.gaze+(1.-attention.interest)*(.085+.255*idle)*glance;
        return {std::clamp(yaw,-.62,.62),
                (.018+.04*idle)*std::sin(phase(113+id%9,97))+.16*attention.nod,
                idle*(.015+.014*breath),idle*(.045*hand+.02*breath),
                closure(id,tick,blend),attention.alert,attention.smile,
                (id%2 ? 1. : -1.)*attention.beat};
    }
};
}
