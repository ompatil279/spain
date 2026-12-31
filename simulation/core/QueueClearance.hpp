#pragma once
#include "ShopBypass.hpp"
#include <algorithm>
#include <deque>
#include <vector>

namespace UrbanX {

// A shop has one narrow doorway. Hold its shared schedule when a step would
// enter somebody's space. Never redirect the player or push a pedestrian.
class QueueClearance {
    struct Hold { std::int64_t first,last; };
    std::deque<Hold> holds;
    std::int64_t lastTick=0, delay=0, oldest=0;
    static constexpr unsigned maxRuns=1024;
    // Motion time excludes stationary holds. Authored time additionally
    // excludes the two lateral legs, so arrivals and service keep their order.
    struct Turn {
        std::int64_t wall,start,prior;
        ShopBypass path;
    };
    std::deque<Turn> turns;
    std::int64_t extra() const {
        return turns.empty() ? 0 : turns.back().prior+turns.back().path.extra();
    }
    bool turning(std::int64_t motion) const {
        if (turns.empty()) return false;
        const auto& t=turns.back();
        return motion-t.start<t.path.across+t.path.extra();
    }
    QueueFrame frame(Counter shop,std::int64_t motion,double blend,int minute) const {
        if (turns.empty()) return shopQueue(shop,motion,blend,minute);
        const auto& t=turns.back();
        const auto& path=t.path;
        const int width=std::abs(path.side);
        const auto age=motion-t.start;
        const bool active=turning(motion);
        const bool lateral=active && (age<width || age>=width+path.across);
        const auto local=active ? t.start-t.prior+std::clamp<std::int64_t>(age-width,0,path.across)
                                : motion-extra();
        auto result=shopQueue(shop,local,lateral ? 0 : blend,minute);
        if (result.staff==Service::Closed) return result;
        // Carry added stride distance only through this pair of visits.
        const auto phase=visitPhase(shop,local);
        for (auto it=turns.rbegin();it!=turns.rend();++it) {
            if (local-(it->start-it->prior)>phase) break;
            auto& person=result.people[it->path.slot];
            if (person.action!=Visit::Away && (!active || it!=turns.rbegin()))
                person.travel+=5*it->path.extra();
        }
        if (active) {
            auto& person=result.people[path.slot];
            const double direction=path.side>0 ? 1. : -1.;
            const double progress=age+blend;
            const double out=std::min(progress,double(width));
            const double back=std::max(0.,progress-width-path.across);
            person.y+=5*direction*(out-back);
            person.travel+=5*(out+back);
            if (lateral) {
                person.action=shopQueue(shop,t.start-t.prior,0,minute).people[path.slot].action;
                person.dx=0;
                person.dy=age<width ? direction : -direction;
            }
        }
        return result;
    }
    void tryTurn(std::int64_t motion,const QueueFrame& a,const QueueFrame& b,
                 const std::vector<Bystander>& nearby) {
        if (turning(motion) || (lastTick-holds.back().first+1)%10!=0) return;
        const auto plan=ShopBypass::plan(a,b,nearby);
        if (!plan.side) return;
        turns.push_back({lastTick,motion,extra(),plan});
        if (turns.size()>maxRuns) {
            turns.pop_front();
            oldest=std::max(oldest,turns.front().wall);
        }
    }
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
                if (segmentGap({b.x-dx,b.y-dy},{b.x,b.y},person)<clearance) return true;
            }
        }
        return false;
    }
    void hold(std::int64_t step) {
        ++delay;
        if (!holds.empty() && holds.back().last==step-1) holds.back().last=step;
        else holds.push_back({step,step});
        if (holds.size()>maxRuns) {
            oldest=std::max(oldest,holds.front().last);
            holds.pop_front();
        }
    }
public:
    static constexpr double clearance=personalSpace;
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
        while (!turns.empty() && turns.back().wall>tick) turns.pop_back();
        lastTick=tick;
    }

    QueueFrame sample(Counter shop,std::int64_t tick,double blend,int minute,
                      const std::vector<Bystander>& nearby) {
        if (tick<0 || !(blend>=0 && blend<1)) return shopQueue(shop,tick,blend,minute);
        // A seek or large unloaded interval has no recorded obstacle samples.
        if (tick<lastTick || tick-lastTick>80) seek(tick);
        while (lastTick<tick) {
            ++lastTick;
            if (nearby.empty()) continue;
            const auto motion=lastTick-delay-1;
            const auto before=frame(shop,motion,0,minute);
            const auto after=frame(shop,motion+1,0,minute);
            if (motion==0 && blocked(QueueFrame{},before,nearby)) hold(lastTick);
            else if (blocked(before,after,nearby)) {
                hold(lastTick);
                tryTurn(motion,before,after,nearby);
            }
        }
        const auto local=tick-delay;
        const auto here=frame(shop,local,0,minute);
        if (local==0 && blocked(QueueFrame{},here,nearby)) return QueueFrame{};
        if (blend==0 || local==INT64_MAX) return here;
        if ((!turning(local) && !holds.empty() && holds.back().last==tick) ||
            (!nearby.empty() && blocked(here,frame(shop,local+1,0,minute),nearby))) return here;
        return frame(shop,local,blend,minute);
    }
};
}
