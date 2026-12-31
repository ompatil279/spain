#pragma once
#include "Shop.hpp"
#include <array>
#include <cmath>

namespace UrbanX {
enum class Visit { Away, Enter, Wait, Order, Collect, Leave };
struct Customer {
    Visit action=Visit::Away;
    // Counter-local centimetres. +Y faces the street, +X along the frontage.
    double x=0,y=0,dx=0,dy=-1,travel=0;
};
struct QueueFrame {
    std::array<Customer,2> people{};
    Service staff=Service::Available;
};

// The player's order owns the pickup display. NPC transactions are ambient,
// with their own goods and no write access to the player's order ledger.
inline Service employeePhase(Service player,const QueueFrame& queue) {
    if (queue.staff==Service::Closed) return Service::Closed;
    if (player==Service::Preparing || player==Service::Ready) return player;
    return queue.staff==Service::Available ? player : queue.staff;
}

inline int visitPhase(Counter shop,std::int64_t tick) {
    const int cycle=shop==Counter::Cafe ? 800 : 940;
    return int((tick%cycle+(shop==Counter::Cafe ? 0 : 730))%cycle);
}

// Authored two-person arrivals. A single door serves two lanes inside the
// shop. Reconstruct directly at any tick so unloading cannot duplicate sales.
inline QueueFrame shopQueue(Counter shop,std::int64_t tick,double blend,int minute) {
    QueueFrame frame;
    if (tick<0 || !(blend>=0 && blend<1) || minute<(shop==Counter::Cafe ? 420 : 540)
        || minute>=1200) {
        frame.staff=Service::Closed;
        return frame;
    }
    const int duration=Shops::duration(shop);
    const double t=visitPhase(shop,tick)+blend;
    const int first=96;
    const int second=first+duration+60;
    for (int i=0;i<2;++i) {
        auto& p=frame.people[i];
        const double arrival=i*62;
        const double start=i ? second : first;
        const double pickup=start+duration;
        const double exit=pickup+20;
        if (t<arrival || t>=exit+82) continue;
        auto move=[&](Visit action,double x,double y,double u,double v,double progress) {
            const double dx=u-x,dy=v-y;
            p={action,x+dx*progress,y+dy*progress,dx,dy,std::hypot(dx,dy)*progress};
        };
        const double age=t-arrival;
        if (age<38) move(Visit::Enter,-108,440,-108,218,age/38);
        else if (age<62) move(Visit::Enter,-108,218,22,218,(age-38)/24);
        else if (t<start-20) p={Visit::Wait,22,218};
        else if (t<start) move(Visit::Enter,22,218,22,113,(t-start+20)/20);
        else if (t<exit) {
            p={t<pickup ? Visit::Order : Visit::Collect,22,113};
            frame.staff=t<pickup ? Service::Preparing : Service::Ready;
        } else if (t<exit+24) move(Visit::Leave,22,113,-108,113,(t-exit)/24);
        else move(Visit::Leave,-108,113,-108,440,(t-exit-24)/58);
        if (age>=38) p.travel+=222;
        if (age>=62) p.travel+=130;
        if (t>=start) p.travel+=105;
        if (t>=exit+24) p.travel+=130;
    }
    return frame;
}
}
