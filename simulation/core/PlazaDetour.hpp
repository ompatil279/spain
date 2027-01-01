#pragma once
#include "PlazaGrid.hpp"
#include "PlazaRoutes.hpp"
#include <memory>

namespace UrbanX {
struct PlazaVisitor {
    double east=0,north=0;
    bool present=false;
};

struct PlazaDetour {
    struct Point { double east,north; };
    Point start{};
    std::vector<Point> path;
    int resume=0;

    static Point point(int index) {
        return {25.*(index%plazaWidth)-2400,25.*(index/plazaWidth)-1000};
    }
    static int index(Point p) {
        if (!(p.east>=-2400 && p.east<=-150 && p.north>=-1000 && p.north<=1000)) return -1;
        return int(std::round((p.north+1000)/25))*plazaWidth+int(std::round((p.east+2400)/25));
    }
    static double distance(Point a,Point b) {
        return std::hypot(a.east-b.east,a.north-b.north);
    }
    static bool safe(Point a,Point b,PlazaVisitor visitor) {
        if (!visitor.present) return true;
        const double x=b.east-a.east,y=b.north-a.north,len=x*x+y*y;
        const double u=len==0 ? 0 : std::clamp(((visitor.east-a.east)*x+
                                                (visitor.north-a.north)*y)/len,0.,1.);
        return std::hypot(a.east+u*x-visitor.east,a.north+u*y-visitor.north)>=75;
    }
    // Round only interior grid turns. The full curve stays within the
    // cleared 25 cm square at the corner, including its connecting chords.
    void roundCorners(PlazaVisitor visitor) {
        std::vector<Point> rounded;
        for (size_t i=0;i<path.size();++i) {
            const auto b=path[i];
            if (i>0 && i+1<path.size()) {
                const auto a=path[i-1],c=path[i+1];
                const double ax=a.east-b.east,ay=a.north-b.north;
                const double cx=c.east-b.east,cy=c.north-b.north;
                if (distance(a,b)==25 && distance(b,c)==25 && ax*cx+ay*cy==0) {
                    std::array<Point,5> arc{};
                    bool valid=true;
                    for (int j=0;j<=4;++j) {
                        const double t=j*.25,u=1-t;
                        arc[j]={b.east+.4*(u*u*ax+t*t*cx),b.north+.4*(u*u*ay+t*t*cy)};
                        if (j && !safe(arc[j-1],arc[j],visitor)) valid=false;
                    }
                    if (valid) {
                        rounded.insert(rounded.end(),arc.begin(),arc.end());
                        continue;
                    }
                }
            }
            rounded.push_back(b);
        }
        path.swap(rounded);
    }
    using Progress=std::array<int,PlazaRoutes::count>;
    using Reservations=std::array<const PlazaDetour*,PlazaRoutes::count>;
    static std::shared_ptr<const PlazaDetour> plan(const PlazaRoutes& routes,int id,
                                                  const Progress& progress,PlazaVisitor visitor,
                                                  const Reservations& active={}) {
        if (!visitor.present || id<0 || id>=PlazaRoutes::count) return {};
        Pose p;
        if (!routes.pose(id,progress[id]*.25,p) || p.flags || p.distance==0) return {};
        const Point start{p.east,p.north},obstacle{visitor.east,visitor.north};
        const int origin=index(start);
        if (origin<0 || plazaGrid[origin]!='.' || !safe(start,point(origin),visitor)) return {};

        // Reserve the entire remaining swept route of each peer. The 85 cm
        // radius includes 60 cm spacing, half a cell diagonal and half a
        // 12.75 cm route step. This also covers off-grid endpoint links.
        constexpr int cells=plazaWidth*plazaHeight;
        std::vector<int> parent(cells,-1);
        auto exclude=[&](Point peer) {
            if (std::abs(peer.east-start.east)>630 || std::abs(peer.north-start.north)>630) return;
            const int k=index(peer);
            if (k<0) return;
            for (int y=std::max(0,k/plazaWidth-4);y<=std::min(plazaHeight-1,k/plazaWidth+4);++y)
                for (int x=std::max(0,k%plazaWidth-4);x<=std::min(plazaWidth-1,k%plazaWidth+4);++x) {
                    const int n=y*plazaWidth+x;
                    const auto q=point(n);
                    const double dx=q.east-peer.east,dy=q.north-peer.north;
                    if (dx*dx+dy*dy<85*85) parent[n]=-2;
                }
        };
        for (int j=0;j<PlazaRoutes::count;++j) if (j!=id) {
            for (int t=progress[j]/4;t<PlazaRoutes::ticks;++t) {
                if (const auto* cell=routes.at(j,t)) exclude({cell->pose.east,cell->pose.north});
            }
            if (!active[j]) continue;
            // A detour leg is at most 25 cm. Reserve its midpoint too so
            // the maximum unsampled distance is 6.25 cm, even when paused.
            auto prior=active[j]->start;
            exclude(prior);
            for (auto q:active[j]->path) {
                exclude({(prior.east+q.east)*.5,(prior.north+q.north)*.5});
                exclude(q);
                prior=q;
            }
        }
        if (parent[origin]!=-1) return {};
        // Uniform edges make breadth-first search optimal in cell count.
        std::vector<int> queue{origin};
        parent[origin]=origin;
        size_t begin=0;
        for (int depth=0;depth<20 && begin<queue.size();++depth) {
            const size_t limit=queue.size();
            for (;begin<limit;++begin) {
                const int current=queue[begin];
                for (int n:{current-1,current+1,current-plazaWidth,current+plazaWidth}) {
                    if (n<0 || n>=cells || parent[n]!=-1 || plazaGrid[n]!='.' ||
                        std::abs(n%plazaWidth-current%plazaWidth)>1 ||
                        !safe(point(current),point(n),visitor)) continue;
                    parent[n]=current;
                    queue.push_back(n);
                }
            }
        }
        // Return to the earliest reachable walking pose beyond the blocker.
        for (int t=progress[id]/4+1;t<=progress[id]/4+120;++t) {
            const auto* cell=routes.at(id,t);
            if (!cell || cell->pose.flags) break;
            const Point goal{cell->pose.east,cell->pose.north};
            const int target=index(goal);
            if (target<0 || parent[target]<0 || distance(goal,obstacle)<100 ||
                (goal.east-obstacle.east)*(start.east-obstacle.east)+
                (goal.north-obstacle.north)*(start.north-obstacle.north)>=0 ||
                !safe(point(target),goal,visitor)) continue;
            // Reject a snapped final link that would immediately double back.
            const auto* next=routes.at(id,t+1);
            const auto snapped=point(target);
            if (!next || (goal.east-snapped.east)*(next->pose.east-goal.east)+
                         (goal.north-snapped.north)*(next->pose.north-goal.north)<0) continue;
            auto result=std::make_shared<PlazaDetour>();
            result->start=start;
            result->resume=t;
            result->path.push_back(goal);
            for (int n=target;n!=origin;n=parent[n]) result->path.push_back(point(n));
            result->path.push_back(point(origin));
            std::reverse(result->path.begin(),result->path.end());
            result->roundCorners(visitor);
            return result;
        }
        return {};
    }
};
}
