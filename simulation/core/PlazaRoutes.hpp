#pragma once
#include "Plaza.hpp"

namespace UrbanX {
// A cell covers the entire path swept during a 50 ms interval. If two
// cells overlap, the earlier walker must clear its cell before the later
// walker enters. The pilot has no conflicts in equal or adjacent cells.
class PlazaRoutes {
public:
    static constexpr int count=12, ticks=1200;
    struct Cell {
        Pose pose;
        std::array<unsigned short,count> release{};
    };
private:
    struct Track {
        int first=-1;
        std::vector<Cell> steps;
    };
    std::array<Track,count> tracks;
    static double gap(double a,double b,double c,double d) {
        return std::max({0.,std::min(a,b)-std::max(c,d),std::min(c,d)-std::max(a,b)});
    }
    static const Pose& end(const Track& track,size_t i) {
        return track.steps[std::min(i+1,track.steps.size()-1)].pose;
    }
public:
    bool build(const Plaza& source) {
        std::array<Track,count> pending;
        for (int t=0;t<ticks;++t) {
            for (const auto& p:source.sample(t,0).actors) {
                auto& track=pending[p.id];
                if (track.first<0) track.first=t;
                track.steps.push_back({p,{}});
            }
        }
        bool populated=false;
        for (int i=0;i<count;++i) {
            auto& a=pending[i];
            populated|=!a.steps.empty();
            for (int j=0;j<i;++j) {
                auto& b=pending[j];
                for (size_t u=0;u<a.steps.size();++u) {
                    auto& x=a.steps[u];
                    const auto& xe=end(a,u);
                    for (size_t v=0;v<b.steps.size();++v) {
                        auto& y=b.steps[v];
                        const auto& ye=end(b,v);
                        const double dx=gap(x.pose.east,xe.east,y.pose.east,ye.east);
                        if (dx>=60) continue;
                        const double dy=gap(x.pose.north,xe.north,y.pose.north,ye.north);
                        if (dx*dx+dy*dy>=3600) continue;
                        const int ta=a.first+int(u),tb=b.first+int(v);
                        if (std::abs(ta-tb)<=1) return false;
                        if (ta>tb) x.release[j]=static_cast<unsigned short>(tb+1);
                        else y.release[i]=static_cast<unsigned short>(ta+1);
                    }
                }
            }
        }
        if (!populated) return false;
        tracks.swap(pending);
        return true;
    }
    const Cell* at(int id,int tick) const {
        if (id<0 || id>=count || tick<0 || tick>=ticks) return nullptr;
        const auto& track=tracks[id];
        const int index=tick-track.first;
        return index>=0 && size_t(index)<track.steps.size() ? &track.steps[index] : nullptr;
    }
    bool pose(int id,double time,Pose& out) const {
        if (!(time>=0 && time<ticks)) return false;
        const int tick=int(time);
        const auto* a=at(id,tick);
        if (!a) return false;
        out=a->pose;
        if (const auto* b=at(id,tick+1)) {
            const double u=time-tick;
            out.east+=(b->pose.east-out.east)*u;
            out.north+=(b->pose.north-out.north)*u;
            out.distance+=(b->pose.distance-out.distance)*u;
            out.yaw+=shortTurn(out.yaw,b->pose.yaw)*u;
        }
        return true;
    }
};
}
