#pragma once
#include "PlazaDetour.hpp"
#include <deque>
#include <functional>

namespace UrbanX {

// One independent clock per route. Quarter ticks are exact at every frame
// rate. Only the fixed simulation step commits new progress.
class PlazaCrowd {
public:
    // Source and target positions in east/north cm. Never retained in history.
    using Sight=std::function<bool(double,double,double,double)>;
private:
    struct Walker {
        int quarter=0,rate=4,blocked=0;
        double extra=0,heading=0,gaitWeight=0;
        int waited=0;
        bool facing=false;
        std::shared_ptr<const PlazaDetour> route;
        size_t waypoint=0;
        Pose walking;
        WalkerAttention attention,goal;
        PlazaDialogue conversation;
        const PlazaLine* line=nullptr;
        int lineTick=0;
    };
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
    static void advance(const PlazaRoutes& routes,int id,Walker& w,PlazaVisitor visitor) {
        const auto& path=w.route->path;
        auto& p=w.walking;
        const PlazaDetour::Point here{p.east,p.north};
        while (w.waypoint<path.size() && PlazaDetour::distance(here,path[w.waypoint])<1e-6)
            ++w.waypoint;
        if (w.waypoint==path.size()) {
            w.quarter=w.route->resume*4;
            w.extra=p.distance-routes.at(id,w.route->resume)->pose.distance;
            w.route.reset();
            w.rate=4;
            return;
        }
        const auto target=path[w.waypoint];
        const double len=PlazaDetour::distance(here,target);
        const double u=std::min(1.,5./len);
        const double de=(target.east-p.east)*u,dn=(target.north-p.north)*u;
        if (!PlazaDetour::safe(here,{p.east+de,p.north+dn},visitor) &&
            (visitor.east-p.east)*de+(visitor.north-p.north)*dn>0) return;
        p.yaw=std::atan2(de,dn)*57.29577951308232;
        p.distance+=len*u;
        p.east+=de;
        p.north+=dn;
    }
    static bool locate(const PlazaRoutes& routes,const State& state,int id,Pose& p) {
        if (state[id].route) {
            p=state[id].walking;
            return true;
        }
        return routes.pose(id,state[id].quarter*.25,p);
    }
    static void companions(const PlazaRoutes& routes,const State& state,State& next) {
        // The two family members in the pilot schedule are IDs 3 and 4.
        // Hold only the walker opening the gap. Bound the wait so a blocked
        // companion cannot prevent the other walker from finishing forever.
        Pose a,b,x,y;
        if (!locate(routes,state,3,a) || !locate(routes,state,4,b) ||
            !locate(routes,next,3,x) || !locate(routes,next,4,y) || a.flags || b.flags) return;
        auto gap=[](const Pose& l,const Pose& r) {
            return std::hypot(l.east-r.east,l.north-r.north);
        };
        const double before=gap(a,b),after=gap(x,y);
        if (before<=175) {
            next[3].waited=next[4].waited=0;
            return;
        }
        int leader=state[3].waited ? 3 : state[4].waited ? 4 : -1;
        if (leader<0) {
            if (after<=220 || after<=before) return;
            leader=gap(x,b)>gap(a,y) ? 3 : 4;
        }
        if (state[leader].waited>=60) return;
        next[leader]=state[leader];
        ++next[leader].waited;
    }
    static void turn(const PlazaRoutes& routes,const State& state,State& next) {
        for (int i=0;i<PlazaRoutes::count;++i) {
            Pose goal,prior;
            if (!locate(routes,next,i,goal)) continue;
            const bool visible=locate(routes,state,i,prior);
            const double movement=visible ? std::hypot(goal.east-prior.east,goal.north-prior.north) : 0;
            const double target=std::min(1.,movement/4.);
            next[i].gaitWeight=state[i].gaitWeight+
                std::clamp(target-state[i].gaitWeight,-.125,.125);
            double heading=goal.yaw;
            if (state[i].facing) heading=state[i].heading;
            else if (visible) heading=prior.yaw;
            // Maximum 240 degrees/s at 20 Hz. Keep heading in rewind state.
            next[i].heading=std::remainder(heading+std::clamp(shortTurn(heading,goal.yaw),-12.,12.),360.);
            next[i].facing=true;
        }
    }
    static void observe(const PlazaRoutes& routes,State& next,PlazaVisitor visitor,const Sight& sight) {
        // Sample the resolved positions once. Looking never changes the route.
        std::array<Pose,PlazaRoutes::count> poses{};
        std::array<bool,PlazaRoutes::count> visible{};
        for (int i=0;i<PlazaRoutes::count;++i) {
            auto& p=poses[i];
            visible[i]=locate(routes,next,i,p) && !hiddenAtStart(p,visitor);
        }
        std::array<SocialCue,PlazaRoutes::count> cues{};
        for (const auto& plan:plazaDialogues) {
            const int a=plan.first,b=plan.second;
            const auto& x=poses[a];
            const auto& y=poses[b];
            // The first member owns the shared clock. A missing partner,
            // an active detour or a player in personal space breaks contact.
            auto& exchange=next[a].conversation;
            auto crowded=[&](const Pose& p) {
                return visitor.present && std::hypot(visitor.east-p.east,visitor.north-p.north)<115;
            };
            const bool interrupted=!visible[a] || !visible[b] || next[a].route || next[b].route ||
                                   crowded(x) || crowded(y);
            auto clear=[&](){ return !sight || sight(x.east,x.north,y.east,y.north); };
            const auto* line=exchange.advance(plan,std::hypot(x.east-y.east,x.north-y.north),interrupted,clear);
            for (int id:{a,b}) {
                cues[id]=exchange.cue(plan,id,line);
                next[id].line=cues[id].line;
                next[id].lineTick=cues[id].line ? exchange.elapsed-1 : 0;
            }
        }
        for (int i=0;i<PlazaRoutes::count;++i) {
            if (!visible[i]) {
                next[i].attention=next[i].goal={};
                continue;
            }
            auto& w=next[i];
            const auto& p=poses[i];
            WalkerFocus focus;
            auto consider=[&](double east,double north,bool player) {
                WalkerFocus candidate=focus;
                if (candidate.consider(east-p.east,north-p.north,w.heading,player) &&
                    (!sight || sight(p.east,p.north,east,north))) focus=candidate;
            };
            if (visitor.present) consider(visitor.east,visitor.north,true);
            const auto& cue=cues[i];
            if (!focus.player && cue.partner>=0) {
                const auto& peer=poses[cue.partner];
                // Conversation already passed sight. Look across at the
                // partner when in front, never twist around to face behind.
                focus.consider(peer.east-p.east,peer.north-p.north,w.heading,false);
            }
            if (!focus.player && cue.partner<0) for (int j=0;j<PlazaRoutes::count;++j) {
                if (i==j || !visible[j]) continue;
                consider(poses[j].east,poses[j].north,false);
            }
            // Start easing at the first committed observation. Interpolating
            // this fixed pair avoids extra scene queries on paused frames.
            w.attention=w.goal;
            w.goal=w.attention.advance(focus,cue.beat,cue.nod);
        }
    }
    static bool hiddenAtStart(const Pose& p,PlazaVisitor visitor) {
        return visitor.present && p.distance==0 &&
               std::hypot(p.east-visitor.east,p.north-visitor.north)<75;
    }
    static State step(const PlazaRoutes& routes,const State& state,PlazaVisitor visitor,bool commit,const Sight& sight) {
        State next=state;
        // Resolve simultaneous requests by stable ID. The input state
        // retains each existing reservation until the end of this tick.
        PlazaDetour::Reservations active{};
        for (int j=0;j<PlazaRoutes::count;++j) active[j]=state[j].route.get();
        for (int i=0;i<PlazaRoutes::count;++i) {
            auto& w=next[i];
            if (w.route) {
                advance(routes,i,w,visitor);
                continue;
            }
            const double time=w.quarter*.25;
            if (time>=PlazaRoutes::ticks) continue;
            const int cell=int(time);
            int rate=std::min(w.rate+1,playerRate(routes,i,time,visitor));
            if (reserved(routes.at(i,cell+1),state)) rate=0;
            else if (reserved(routes.at(i,cell+2),state,4)) rate=std::min(rate,2);
            while (rate>0 && !clear(routes,i,time,time+rate*.25,visitor)) --rate;
            const bool playerBlock=rate==0 && visitor.present &&
                !clear(routes,i,time,time+.25,visitor);
            w.blocked=playerBlock ? (w.blocked%40)+1 : 0;
            if (commit && w.blocked==40) {
                PlazaDetour::Progress progress{};
                for (int j=0;j<PlazaRoutes::count;++j) progress[j]=state[j].quarter;
                w.route=PlazaDetour::plan(routes,i,progress,visitor,active);
                if (w.route) {
                    routes.pose(i,time,w.walking);
                    w.walking.distance+=w.extra;
                    w.waypoint=0;
                    w.blocked=0;
                    active[i]=w.route.get();
                }
            }
            w.rate=rate;
            w.quarter+=rate;
        }
        companions(routes,state,next);
        turn(routes,state,next);
        if (commit) observe(routes,next,visitor,sight);
        return next;
    }
public:
    void reset() { history.clear(); last=-1; }
    Snapshot sample(const PlazaRoutes& routes,std::int64_t tick,double blend,PlazaVisitor visitor={},
                    const Sight& sight={}) {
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
            history.push_back(step(routes,history.back(),visitor,true,sight));
            if (history.size()>1201) history.pop_front();
            ++last;
        }
        const auto& now=history.back();
        const auto next=blend>0 ? step(routes,now,visitor,false,sight) : now;
        for (int i=0;i<PlazaRoutes::count;++i) {
            const auto attention=now[i].attention.interpolate(now[i].goal,blend);
            const double gait=now[i].gaitWeight+blend*(next[i].gaitWeight-now[i].gaitWeight);
            const auto facing=[&](double original) {
                Pose initial;
                const double heading=now[i].facing ? now[i].heading :
                    (locate(routes,now,i,initial) ? initial.yaw : original);
                return next[i].facing ? heading+blend*shortTurn(heading,next[i].heading) : heading;
            };
            if (now[i].route) {
                Pose pose=now[i].walking;
                const auto& future=next[i].walking;
                pose.east+=blend*(future.east-pose.east);
                pose.north+=blend*(future.north-pose.north);
                pose.distance+=blend*(future.distance-pose.distance);
                pose.yaw=facing(pose.yaw);
                pose.gaitWeight=gait;
                pose.attention=attention;
                result.actors.push_back(pose);
                continue;
            }
            const double time=(now[i].quarter+blend*(next[i].quarter-now[i].quarter))*.25;
            Pose p;
            if (!routes.pose(i,time,p)) continue;
            // A player can already occupy a start point when the clip loads.
            if (hiddenAtStart(p,visitor)) continue;
            p.distance+=now[i].extra;
            p.yaw=facing(p.yaw);
            p.gaitWeight=gait;
            p.attention=attention;
            p.line=now[i].line;
            p.lineTick=now[i].lineTick;
            result.actors.push_back(p);
        }
        return result;
    }
};
}
