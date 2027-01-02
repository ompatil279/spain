#pragma once
#include <algorithm>
#include <cmath>

namespace UrbanX {
// Relative positions in cm, heading clockwise from north in degrees.
// Consider peers in stable ID order so equal distances have a fixed winner.
struct WalkerFocus {
    double distance=0,angle=0;
    bool player=false;

    bool consider(double east,double north,double heading,bool visitor) {
        const double d2=east*east+north*north;
        const double radius=visitor ? 300. : 175.;
        if (!(d2>=1 && d2<=radius*radius) || !std::isfinite(heading)) return false;
        constexpr double pi=3.141592653589793;
        const double bearing=std::remainder(std::atan2(east,north)-heading*(pi/180),2*pi);
        if (std::abs(bearing)>pi*.4) return false;
        const double d=std::sqrt(d2);
        if (distance>0 && (player!=visitor ? player : distance<=d)) return false;
        distance=d;
        angle=std::clamp(bearing,-.62,.62);
        player=visitor;
        return true;
    }
};

// All four channels are part of the fixed-step rewind state. Gaze is
// already weighted, so a lost target fades smoothly into the idle glance.
struct WalkerAttention {
    double gaze=0,interest=0,smile=0,alert=0;

    double beat=0,nod=0;

    WalkerAttention advance(const WalkerFocus& focus,double gesture=0,double listen=0) const {
        const bool active=focus.distance>0;
        const double strength=active ? (focus.player ? 1. : .65) : 0.;
        const double close=active ? std::clamp((125.-focus.distance)/40.,0.,1.) : 0.;
        const double friendly=(focus.player ? 1. : .4)*strength*(1.-close);
        auto move=[](double a,double b,double step) {
            return a+std::clamp(b-a,-step,step);
        };
        return {move(gaze,strength*focus.angle,.085),move(interest,strength,.125),
                move(smile,friendly,.1),move(alert,close,.16),
                move(beat,gesture,.15),move(nod,listen,.23)};
    }

    WalkerAttention interpolate(const WalkerAttention& next,double blend) const {
        return {gaze+blend*(next.gaze-gaze),interest+blend*(next.interest-interest),
                smile+blend*(next.smile-smile),alert+blend*(next.alert-alert),
                beat+blend*(next.beat-beat),nod+blend*(next.nod-nod)};
    }
};
}
