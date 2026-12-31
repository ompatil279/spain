#pragma once
#include "ShopQueue.hpp"
#include <algorithm>
#include <deque>
#include <vector>

namespace UrbanX {
struct Bystander { double x,y; }; // centimetres from the counter, on this floor

// A shop has one narrow doorway. Hold its shared schedule when a step would
// enter somebody's space. Never redirect the player or push a pedestrian.
class QueueClearance {
    struct Hold { std::int64_t first,last; };
    std::deque<Hold> holds;
    std::int64_t lastTick=0, delay=0, oldest=0;
    static constexpr unsigned maxRuns=1024;
    static bool blocked(const QueueFrame& before,const QueueFrame& after,
                        const std::vector<Bystander>& nearby) {
        for (unsigned i=0;i<2;++i) {
            const auto& a=before.people[i];
            const auto& b=after.people[i];
            if (b.action==Visit::Away) continue;
            const bool entering=a.action==Visit::Away;
            const double dx=entering ? 0 : b.x-a.x,dy=entering ? 0 : b.y-a.y;
            const double length2=dx*dx+dy*dy;
            if (!entering && length2==0) continue;
            for (auto person:nearby) {
                const double x=person.x-b.x,y=person.y-b.y;
                // If somebody walks into a stationary customer, allow escape.
                if (!entering && (x+dx)*dx+(y+dy)*dy<=0) continue;
                const double t=entering ? 0 : std::clamp(-(x*dx+y*dy)/length2,0.,1.);
                if (std::hypot(x+t*dx,y+t*dy)<clearance) return true;
            }
        }
        return false;
    }
    void hold(std::int64_t step) {
        ++delay;
        if (!holds.empty() && holds.back().last==step-1) holds.back().last=step;
        else holds.push_back({step,step});
        if (holds.size()>maxRuns) {
            oldest=holds.front().last;
            holds.pop_front();
        }
    }
public:
    static constexpr double clearance=75.;
    std::int64_t waited() const { return delay; }
    void seek(std::int64_t tick) {
        if (tick<oldest || tick<=0) { *this=QueueClearance{}; }
        tick=std::max<std::int64_t>(0,tick);
        while (!holds.empty() && holds.back().last>tick) {
            auto& h=holds.back();
            if (h.first<=tick) {
                delay-=h.last-tick;
                h.last=tick;
            } else {
                delay-=h.last-h.first+1;
                holds.pop_back();
            }
        }
        lastTick=tick;
    }

    QueueFrame sample(Counter shop,std::int64_t tick,double blend,int minute,
                      const std::vector<Bystander>& nearby) {
        if (tick<0 || !(blend>=0 && blend<1)) return shopQueue(shop,tick,blend,minute);
        // A seek or large unloaded interval has no recorded obstacle samples.
        if (tick<lastTick || tick-lastTick>80) seek(tick);
        while (lastTick<tick) {
            ++lastTick;
            const auto next=lastTick-delay;
            if (!nearby.empty() && ((next==1 && blocked(QueueFrame{},shopQueue(shop,0,0,minute),nearby)) ||
                blocked(shopQueue(shop,next-1,0,minute),shopQueue(shop,next,0,minute),nearby)))
                hold(lastTick);
        }
        const auto local=tick-delay;
        const auto here=shopQueue(shop,local,0,minute);
        if (local==0 && blocked(QueueFrame{},here,nearby)) return QueueFrame{};
        if (blend==0 || local==INT64_MAX) return here;
        if ((!holds.empty() && holds.back().last==tick) ||
            (!nearby.empty() && blocked(here,shopQueue(shop,local+1,0,minute),nearby))) return here;
        return shopQueue(shop,local,blend,minute);
    }
};
}
