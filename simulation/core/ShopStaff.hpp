#pragma once
#include "Shop.hpp"
#include <cmath>

namespace UrbanX {
// A review-scale stationary employee. Coordinates are centimetres in the
// actor's local frame (X faces the customer). No root motion or collision.
struct StaffPoint { double x,y,z; };
struct StaffPose {
    bool visible=false;
    StaffPoint elbow[2]{}, hand[2]{};
};

inline StaffPose staffPose(Counter counter, Service phase, std::int64_t tick, double blend) {
    StaffPose result;
    if (phase==Service::Closed || tick<0 || !std::isfinite(blend) || blend<0 || blend>=1)
        return result;
    result.visible=true;
    // Keep time bounded before conversion to double. Periods are exact
    // multiples of simulation ticks, so seeking reconstructs the same pose.
    constexpr double tau=6.283185307179586;
    const double cycle=tau*(double(tick%80)+blend)/80.;
    for (unsigned side=0;side<2;++side) {
        const double sign=side ? 1. : -1.;
        result.elbow[side]={5.,sign*22.,105.};
        result.hand[side]={12.,sign*19.,87.};
        if (phase==Service::Preparing) {
            const double swing=std::sin(cycle+side*tau/2);
            result.elbow[side]={19.,sign*22.,111.};
            result.hand[side]={counter==Counter::Cafe ? 40.+4.*swing : 35.+5.*swing,
                               sign*(12.+4.*swing),113.+3.*std::cos(cycle)};
        } else if (phase==Service::Ready) {
            result.elbow[side]={19.,sign*20.,112.};
            result.hand[side]={44.,sign*12.,116.};
        } else if (phase==Service::Collected && side==1) {
            // Small acknowledgement, no locomotion or item transfer.
            result.elbow[side]={12.,25.,118.};
            result.hand[side]={16.,23.+3.*std::sin(cycle),137.};
        }
    }
    return result;
}
}
