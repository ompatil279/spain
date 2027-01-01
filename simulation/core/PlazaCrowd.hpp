#pragma once
#include "PlazaRoutes.hpp"
#include <deque>

namespace UrbanX {
struct PlazaVisitor {
    double east=0,north=0;
    bool present=false;
};

// One independent clock per route. Quarter ticks are exact at every frame
// rate. Only the fixed simulation step commits new progress.
class PlazaCrowd {
    struct Walker { int quarter=0,rate=4; };
    using State=std::array<Walker,PlazaRoutes::count>;
    std::deque<State> history;
    std::int64_t last=-1;
    static bool reserved(const PlazaRoutes::Cell* cell,const State& state,int lookahead=0) {
        if (!cell) return false;
        for (int j=0;j<PlazaRoutes::count;++j)
            if (state[j].quarter+lookahead<4*cell->release[j]) return true;
        return false;
    }
    static int playerRate(const PlazaRoutes& routes,int id,double time,PlazaVisitor visitor) {
        if (!visitor.present) return 4;
        Pose a,b;
        if (!routes.pose(id,time,a)) {
            if (routes.pose(id,int(time)+1,b) &&
                std::hypot(b.east-visitor.east,b.north-visitor.north)<75) return 0;
            return 4;
        }
        if (a.distance==0 && std::hypot(a.east-visitor.east,a.north-visitor.north)<75) return 0;
        if (!routes.pose(id,time+1,b)) return 4;
        const double x=visitor.east-a.east,y=visitor.north-a.north;
        if (x*(b.east-a.east)+y*(b.north-a.north)<=0) return 4;
        const double gap=std::hypot(x,y);
        return gap<100 ? 1 : gap<125 ? 2 : gap<150 ? 3 : 4;
    }
    // Check each linear subsegment, including turns between two samples.
    static bool clear(const PlazaRoutes& routes,int id,double start,double finish,PlazaVisitor visitor) {
        if (!visitor.present) return true;
        Pose a,b;
        if (!routes.pose(id,start,a)) return true;
        while (start<finish) {
            start=std::min(finish,double(int(start)+1));
            if (!routes.pose(id,start,b)) break;
            const double dx=b.east-a.east,dy=b.north-a.north;
            const double x=visitor.east-a.east,y=visitor.north-a.north;
            const double dot=x*dx+y*dy;
            if (dot>0) {
                const double t=std::min(1.,dot/(dx*dx+dy*dy));
                if (std::hypot(x-t*dx,y-t*dy)<75) return false;
            }
            a=b;
        }
        return true;
    }
    static State step(const PlazaRoutes& routes,const State& state,PlazaVisitor visitor) {
        State next=state;
        for (int i=0;i<PlazaRoutes::count;++i) {
            auto& w=next[i];
            const double time=w.quarter*.25;
            if (time>=PlazaRoutes::ticks) continue;
            const int cell=int(time);
            int rate=std::min(w.rate+1,playerRate(routes,i,time,visitor));
            if (reserved(routes.at(i,cell+1),state)) rate=0;
            else if (reserved(routes.at(i,cell+2),state,4)) rate=std::min(rate,2);
            while (rate>0 && !clear(routes,i,time,time+rate*.25,visitor)) --rate;
            w.rate=rate;
            w.quarter+=rate;
        }
        return next;
    }
public:
    void reset() { history.clear(); last=-1; }
    Snapshot sample(const PlazaRoutes& routes,std::int64_t tick,double blend,PlazaVisitor visitor={}) {
        Snapshot result;
        if (tick<0 || !(blend>=0 && blend<1)) return result;
        if (tick<last && last-tick<static_cast<std::int64_t>(history.size())) {
            history.resize(history.size()-size_t(last-tick));
            last=tick;
        }
        if (last<0 || tick<last || tick-last>80) {
            reset();
            last=tick;
            State initial{};
            for (auto& w:initial) w.quarter=4*int(std::min<std::int64_t>(tick,PlazaRoutes::ticks));
            history.push_back(initial);
        }
        while (last<tick) {
            history.push_back(step(routes,history.back(),visitor));
            if (history.size()>1201) history.pop_front();
            ++last;
        }
        const auto& now=history.back();
        const auto next=blend>0 ? step(routes,now,visitor) : now;
        for (int i=0;i<PlazaRoutes::count;++i) {
            const double time=(now[i].quarter+blend*(next[i].quarter-now[i].quarter))*.25;
            Pose p;
            if (!routes.pose(i,time,p)) continue;
            // A player can already occupy a start point when the clip loads.
            if (visitor.present && p.distance==0 &&
                std::hypot(p.east-visitor.east,p.north-visitor.north)<75) continue;
            result.actors.push_back(p);
        }
        return result;
    }
};
}
